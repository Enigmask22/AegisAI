import logging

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
        self._tool_registry = ToolRegistry.default_registry()
        self._critic = CriticAgent()

    def query(self, payload: ChatQueryRequest, tenant_id: str) -> ChatQueryResponse:
        intent_result = self._intent_service.classify(payload.query, tenant_id=tenant_id)
        _ = self._planner.build_plan(query=payload.query, intent=intent_result.intent)

        tools = self._route_engine.select_tools(intent=intent_result.intent, tool_mode=payload.tool_mode)
        tools_used = [
            tool_name
            for tool_name in tools
            if self._tool_registry.run(tool_name=tool_name, query=payload.query)
        ]

        citations = self._rag_service.retrieve_context(
            query=payload.query,
            context_scope=payload.context_scope,
            tenant_id=tenant_id,
            top_k=3,
        )
        record_rag_grounded(has_citations=bool(citations))

        if self._strict_mode and not citations:
            answer = "Không đủ bằng chứng trong phạm vi dữ liệu được cấp quyền để trả lời chính xác."
            confidence = 0.20
        else:
            prompt = build_grounded_answer_prompt(query=payload.query, citations=citations)
            answer = self._compose_answer(prompt=prompt, intent=intent_result.intent)
            confidence = self._critic.evaluate(
                citation_count=len(citations),
                tool_call_count=len(tools_used),
                intent_score=intent_result.score,
            )

        return ChatQueryResponse(
            answer=answer,
            citations=citations,
            tools_used=tools_used,
            confidence=confidence,
        )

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
                max_new_tokens=512,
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
