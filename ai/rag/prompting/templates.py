from app.schemas.chat import Citation


def trim_quote(text: str, max_chars: int = 180) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def build_grounded_answer_prompt(query: str, citations: list[Citation]) -> str:
    if not citations:
        return "Không tìm thấy citation phù hợp trong knowledge base nội bộ."

    evidence = "; ".join(f"{item.source_id}: {item.quote}" for item in citations)
    return f"Câu hỏi: {query}. Bằng chứng: {evidence}."
