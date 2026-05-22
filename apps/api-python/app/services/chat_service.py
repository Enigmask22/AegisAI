import json
import logging
from collections.abc import Iterator
from time import perf_counter

from ai.orchestrator.critic import CriticAgent
from ai.orchestrator.planner import PlannerAgent
from ai.orchestrator.registry import ToolRegistry
from ai.orchestrator.router import RouteEngine
from ai.rag.prompting.templates import build_grounded_answer_prompt
from app.core.metrics import record_rag_grounded
from app.schemas.chat import ChatQueryRequest, ChatQueryResponse
from app.services.intent_service import IntentService
from app.services.llm_service import LLMService
from app.services.rag_service import RagService

logger = logging.getLogger(__name__)

# Rough token estimation: ~4 chars per token for Vietnamese/English mixed text
_CHARS_PER_TOKEN = 4


def _estimate_tokens(text: str) -> int:
    return len(text) // _CHARS_PER_TOKEN


def _trim_citations_to_token_budget(citations: list, max_tokens: int) -> list:
    """Drop lowest-scoring citations until total quote chars fit in token budget."""
    if not citations:
        return citations
    total_chars = sum(len(c.quote) for c in citations)
    if _estimate_tokens("x" * total_chars) <= max_tokens:
        return citations
    # Keep citations in descending score order until budget exhausted
    sorted_cites = sorted(citations, key=lambda c: c.score, reverse=True)
    kept = []
    char_budget = 0
    budget_chars = max_tokens * _CHARS_PER_TOKEN
    for c in sorted_cites:
        if char_budget + len(c.quote) > budget_chars and kept:
            logger.info("Token guard: trimmed %d→%d citations (%d→%d est. tokens).",
                         len(citations), len(kept),
                         _estimate_tokens("x" * total_chars), _estimate_tokens("x" * char_budget))
            break
        kept.append(c)
        char_budget += len(c.quote)
    return kept


class ChatService:
    def __init__(
        self,
        rag_service: RagService,
        intent_service: IntentService,
        llm_service: LLMService,
        strict_mode: bool,
    ) -> None:
        self._rag_service = rag_service
        self._intent_service = intent_service
        self._llm_service = llm_service
        self._strict_mode = strict_mode
        self._planner = PlannerAgent()
        self._route_engine = RouteEngine()
        self._tool_registry = ToolRegistry.with_services(
            rag_service=rag_service,
            intent_service=intent_service,
        )
        self._critic = CriticAgent()

    def query(self, payload: ChatQueryRequest, tenant_id: str) -> ChatQueryResponse:
        t_total = perf_counter()

        t0 = perf_counter()
        intent_result = self._intent_service.classify(payload.query, tenant_id=tenant_id)
        logger.info("⏱️  Intent classify: %.2fs", perf_counter() - t0)

        t0 = perf_counter()
        plan = self._planner.build_plan(query=payload.query, intent=intent_result.intent)
        tools = self._route_engine.select_tools(intent=intent_result.intent, tool_mode=payload.tool_mode)
        tools_used = [
            tool_name
            for tool_name in tools
            if self._tool_registry.run(tool_name=tool_name, query=payload.query)
        ]
        logger.info("⏱️  Planner + tools: %.2fs", perf_counter() - t0)

        t0 = perf_counter()
        citations = self._rag_service.retrieve_context(
            query=payload.query,
            context_scope=payload.context_scope,
            tenant_id=tenant_id,
            top_k=3,
        )
        logger.info("⏱️  RAG retrieve: %.2fs (%d citations)", perf_counter() - t0, len(citations))
        record_rag_grounded(has_citations=bool(citations))

        if self._strict_mode and not citations:
            answer = "Không đủ bằng chứng trong phạm vi dữ liệu được cấp quyền để trả lời chính xác."
            confidence = 0.20
        else:
            t0 = perf_counter()
            citations = _trim_citations_to_token_budget(citations, max_tokens=2400)
            prompt = build_grounded_answer_prompt(query=payload.query, citations=citations)
            answer = self._compose_answer(prompt=prompt, intent=intent_result.intent)
            logger.info("⏱️  LLM generate: %.2fs", perf_counter() - t0)
            confidence = self._critic.evaluate(
                citation_count=len(citations),
                tool_call_count=len(tools_used),
                intent_score=intent_result.score,
            )

        logger.info("⏱️  Total query: %.2fs", perf_counter() - t_total)
        return ChatQueryResponse(
            answer=answer,
            citations=citations,
            tools_used=tools_used,
            plan_steps=[s.detail for s in plan.steps],
            confidence=confidence,
        )

    def query_stream(self, payload: ChatQueryRequest, tenant_id: str) -> Iterator[str]:
        """Stream chat response via SSE events — one token at a time."""
        intent_result = self._intent_service.classify(payload.query, tenant_id=tenant_id)

        citations = self._rag_service.retrieve_context(
            query=payload.query,
            context_scope=payload.context_scope,
            tenant_id=tenant_id,
            top_k=3,
        )
        record_rag_grounded(has_citations=bool(citations))

        # Emit citations as first SSE event (after token budget trim)
        citations = _trim_citations_to_token_budget(citations, max_tokens=2400)
        citation_data = [
            {"source_id": c.source_id, "quote": c.quote, "score": c.score}
            for c in citations
        ]
        yield f"data: {json.dumps({'type': 'citations', 'citations': citation_data})}\n\n"

        if self._strict_mode and not citations:
            yield f"data: {json.dumps({'type': 'token', 'token': 'Không đủ bằng chứng trong phạm vi dữ liệu được cấp quyền để trả lời chính xác.'})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'confidence': 0.20})}\n\n"
            return

        prompt = build_grounded_answer_prompt(query=payload.query, citations=citations)
        system_prompt = self._build_system_prompt(intent_result.intent)

        try:
            for token in self._llm_service.generate_stream(
                prompt=prompt,
                system_prompt=system_prompt,
            ):
                yield f"data: {json.dumps({'type': 'token', 'token': token})}\n\n"

            confidence = self._critic.evaluate(
                citation_count=len(citations),
                tool_call_count=0,
                intent_score=intent_result.score,
            )
            yield f"data: {json.dumps({'type': 'done', 'confidence': confidence})}\n\n"
        except Exception as exc:
            logger.error("LLM streaming failed: %s", exc)
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    def _compose_answer(self, prompt: str, intent: str) -> str:
        """
        Gọi LLM thực để sinh câu trả lời có căn cứ.

        Input:
            prompt: str - Prompt đã được build bởi build_grounded_answer_prompt (gồm query + citations).
            intent: str - Intent đã phân loại (dùng để chọn system prompt phù hợp).

        Output:
            str - Câu trả lời từ LLM.

        Flow:
            1. Chọn system prompt phù hợp với intent.
            2. Gọi LLMService.generate().
            3. Fallback về câu trả lời dự phòng nếu LLM lỗi.
        """
        system_prompt = self._build_system_prompt(intent)
        try:
            answer = self._llm_service.generate(
                prompt=prompt,
                max_new_tokens=128,
                temperature=0.1,
                system_prompt=system_prompt,
            )
            logger.info("LLM generated answer for intent=%s, length=%d chars.", intent, len(answer))
            return answer
        except Exception as exc:
            logger.error("LLM generation failed: %s. Falling back to deterministic answer.", exc)
            return (
                f"Không thể sinh câu trả lời từ model tại thời điểm này. "
                f"Vui lòng thử lại sau. (Intent: {intent})"
            )

    @staticmethod
    def _build_system_prompt(intent: str) -> str:
        """Xây dựng system prompt dựa trên intent đã phân loại."""
        base = (
            "Bạn là trợ lý AI doanh nghiệp AegisAI. "
            "Trả lời chính xác, dựa trên dữ kiện được cung cấp. "
            "Nếu không đủ thông tin, hãy nói rõ. "
            "Không tự bịa đặt thông tin không có trong ngữ cảnh."
        )
        intent_guidance: dict[str, str] = {
            "qa": "Trả lời câu hỏi ngắn gọn, có dẫn chứng.",
            "summarize": "Tóm tắt nội dung chính từ ngữ cảnh được cung cấp.",
            "analyze": "Phân tích sâu, nêu điểm mạnh/điểm yếu.",
            "execute": "Đề xuất các hành động cụ thể để thực thi.",
            "troubleshoot": "Chẩn đoán vấn đề và đề xuất giải pháp từng bước.",
            "general": "Trả lời hữu ích, chuyên nghiệp.",
        }
        guidance = intent_guidance.get(intent, intent_guidance["general"])
        return f"{base}\nLoại yêu cầu: {intent}. {guidance}"
