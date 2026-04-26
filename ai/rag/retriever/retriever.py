def retrieve_by_keyword_overlap(
    query: str,
    chunks: list[dict[str, str]],
    top_k: int,
) -> list[dict[str, str | float]]:
    query_terms = {token for token in query.lower().split() if token}
    scored: list[dict[str, str | float]] = []

    for chunk in chunks:
        content_terms = set(chunk["content"].lower().split())
        overlap = len(query_terms.intersection(content_terms))
        if overlap == 0:
            continue
        normalized_score = min(1.0, overlap / max(1, len(query_terms)))
        scored.append(
            {
                "source_id": chunk["source_id"],
                "content": chunk["content"],
                "score": normalized_score,
            }
        )

    scored.sort(key=lambda item: float(item["score"]), reverse=True)
    return scored[:top_k]
