from app.schemas.chat import Citation


def trim_quote(text: str, max_chars: int = 800) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def build_grounded_answer_prompt(query: str, citations: list[Citation]) -> str:
    if not citations:
        return (
            "The user asked: [QUERY START]\n"
            f"{query}\n"
            "[QUERY END]\n\n"
            "[RETRIEVED CONTEXT START]\n"
            "(no relevant citations found in the knowledge base)\n"
            "[RETRIEVED CONTEXT END]\n\n"
            "Instruction: Answer based ONLY on the retrieved context above. "
            "If no context was retrieved, state that you lack sufficient information "
            "and do not fabricate an answer."
        )

    evidence_blocks = []
    for item in citations:
        evidence_blocks.append(
            f"<source id=\"{item.source_id}\" relevance=\"{item.score:.2f}\">\n{item.quote}\n</source>"
        )
    evidence = "\n".join(evidence_blocks)

    return (
        "The user asked: [QUERY START]\n"
        f"{query}\n"
        "[QUERY END]\n\n"
        "[RETRIEVED CONTEXT START]\n"
        f"{evidence}\n"
        "[RETRIEVED CONTEXT END]\n\n"
        "Instructions:\n"
        "1. Answer the query using ONLY information from the retrieved context above.\n"
        "2. The context contains relevant document excerpts — use them to construct your answer.\n"
        "3. If a source document discusses the topic, summarize what it says even if the exact phrase differs.\n"
        "4. Cite the source_id when referencing information.\n"
        "5. Only state you lack information if NONE of the sources discuss the topic at all."
    )
