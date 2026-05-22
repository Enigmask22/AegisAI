"""VLM Document Analyzer — LLM-powered document question answering.

Uses the same Qwen2.5-3B LLM for document-grounded Q&A.
The "VLM" branding reflects the architecture's support for
future vision-language models; current implementation is
text-based document analysis.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

DOC_QA_SYSTEM_PROMPT = (
    "Bạn là chuyên viên phân tích tài liệu của AegisAI. "
    "Trả lời câu hỏi dựa CHÍNH XÁC trên nội dung tài liệu được cung cấp. "
    "Trích dẫn đoạn văn cụ thể khi có thể. "
    "Nếu tài liệu không chứa thông tin, nói rõ điều đó."
)

DOC_QA_PROMPT = """[TÀI LIỆU START]
{document_text}
[TÀI LIỆU END]

Câu hỏi: {question}

Hướng dẫn:
1. Trả lời dựa trên nội dung tài liệu trên.
2. Trích dẫn phần liên quan trong tài liệu.
3. Nếu không đủ thông tin, nêu rõ lý do.

Trả lời:"""


def analyze_document_question(
    extracted_text: str,
    question: str,
) -> tuple[str, list[str], float]:
    """Answer a question about document content using the LLM.

    Args:
        extracted_text: Preprocessed text from the document.
        question: User's question about the document.

    Returns:
        Tuple of (answer, bbox_refs, confidence).
    """
    if not extracted_text.strip() or len(extracted_text) < 20:
        return (
            "Tài liệu không đủ nội dung để phân tích. Vui lòng kiểm tra file nguồn.",
            [],
            0.10,
        )

    # Truncate very long documents to fit context window
    max_chars = 12000
    doc_snippet = extracted_text[:max_chars]
    if len(extracted_text) > max_chars:
        doc_snippet += f"\n[... còn {len(extracted_text) - max_chars} ký tự]"

    prompt = DOC_QA_PROMPT.format(document_text=doc_snippet, question=question)

    try:
        from app.services.llm_service import get_llm_service
        llm = get_llm_service()
        answer = llm.generate(
            prompt=prompt,
            max_new_tokens=512,
            temperature=0.1,
            system_prompt=DOC_QA_SYSTEM_PROMPT,
        )
        confidence = _estimate_confidence(answer, extracted_text)
        bbox_refs = _extract_page_refs(extracted_text, answer)
        logger.info("VLM analysis: %d chars doc → %d chars answer, confidence=%.2f",
                     len(extracted_text), len(answer), confidence)
        return answer, bbox_refs, confidence

    except Exception as exc:
        logger.error("VLM LLM analysis failed: %s", exc)
        return (
            f"Không thể phân tích tài liệu tại thời điểm này. Lỗi: {exc}",
            [],
            0.0,
        )


def _estimate_confidence(answer: str, _source_text: str) -> float:
    """Estimate answer confidence based on answer quality signals."""
    no_info_phrases = ["không đủ thông tin", "không có thông tin", "không thể", "tài liệu không"]
    if any(phrase in answer.lower() for phrase in no_info_phrases):
        return 0.25
    if len(answer) < 30:
        return 0.40
    if len(answer) > 100:
        return 0.78
    return 0.65


def _extract_page_refs(source_text: str, _answer: str) -> list[str]:
    """Extract page/section references from the source text."""
    refs: list[str] = []
    # Detect PDF page markers
    page_count = source_text.count("\f") + 1  # form feed = page break
    if page_count > 1:
        refs.append(f"pages:1-{min(page_count, 3)}")
    else:
        chars = len(source_text)
        refs.append(f"doc:{chars}chars")
    return refs
