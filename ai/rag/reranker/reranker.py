def rerank_chunks(
    query: str,
    chunks: list[dict[str, str | float]],
    top_k: int,
) -> list[dict[str, str | float]]:
    query_len = max(1, len(query.split()))

    reranked: list[dict[str, str | float]] = []
    for chunk in chunks:
        lexical_bonus = min(0.2, len(str(chunk["content"]).split()) / (query_len * 100))
        final_score = min(1.0, float(chunk["score"]) + lexical_bonus)
        reranked.append(
            {
                "source_id": str(chunk["source_id"]),
                "content": str(chunk["content"]),
                "score": round(final_score, 4),
            }
        )

    reranked.sort(key=lambda item: float(item["score"]), reverse=True)
    return reranked[:top_k]
