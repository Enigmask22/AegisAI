from functools import lru_cache

from sentence_transformers import CrossEncoder


def rerank_chunks(
    query: str,
    chunks: list[dict[str, str | float]],
    top_k: int,
) -> list[dict[str, str | float]]:
    try:
        return _rerank_with_cross_encoder(query, chunks, top_k)
    except Exception:
        return _rerank_lexical_fallback(query, chunks, top_k)


@lru_cache(maxsize=1)
def _get_cross_encoder() -> CrossEncoder:
    try:
        from app.core.config import get_settings
        model_name = get_settings().cross_encoder_model
    except Exception:
        model_name = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    return CrossEncoder(model_name)


def _rerank_with_cross_encoder(
    query: str,
    chunks: list[dict[str, str | float]],
    top_k: int,
) -> list[dict[str, str | float]]:
    import math

    model = _get_cross_encoder()
    pairs = [(query, str(ch["content"])) for ch in chunks]
    raw_scores = model.predict(pairs, show_progress_bar=False)

    # Normalize raw logits to [0, 1] via sigmoid + min-max scaling
    sigmoid_scores = [1.0 / (1.0 + math.exp(-s)) for s in raw_scores]
    smin = min(sigmoid_scores)
    smax = max(sigmoid_scores)
    if smax > smin:
        norm_scores = [(s - smin) / (smax - smin) for s in sigmoid_scores]
    else:
        norm_scores = sigmoid_scores

    reranked: list[dict[str, str | float]] = []
    for idx, (chunk, score) in enumerate(zip(chunks, norm_scores)):
        reranked.append({
            "source_id": str(chunk["source_id"]),
            "content": str(chunk["content"]),
            "score": round(float(score), 4),
        })

    reranked.sort(key=lambda item: float(item["score"]), reverse=True)
    return reranked[:top_k]


def _rerank_lexical_fallback(
    query: str,
    chunks: list[dict[str, str | float]],
    top_k: int,
) -> list[dict[str, str | float]]:
    query_terms = set(query.lower().split())

    reranked: list[dict[str, str | float]] = []
    for chunk in chunks:
        content_terms = set(str(chunk["content"]).lower().split())
        overlap = len(query_terms & content_terms)
        lexical_bonus = min(0.15, overlap / max(1, len(query_terms)) * 0.15)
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
