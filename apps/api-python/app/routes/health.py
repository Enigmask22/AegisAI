import logging

from fastapi import APIRouter, Response

from app.core.metrics import METRICS_CONTENT_TYPE, render_metrics

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready_check() -> dict[str, str | dict[str, str]]:
    checks: dict[str, str] = {}

    try:
        __import__("ai.rag.retriever.embedding_retriever")
        checks["vector_store"] = "ok"
    except Exception as exc:
        checks["vector_store"] = f"error: {exc}"

    try:
        from app.services.llm_service import get_llm_service
        llm_svc = get_llm_service()
        checks["llm_service"] = "ready" if llm_svc.is_ready else "not_loaded"
    except Exception as exc:
        checks["llm_service"] = f"error: {exc}"

    try:
        __import__("app.core.config")
        checks["config"] = "loaded"
    except Exception as exc:
        checks["config"] = f"error: {exc}"

    all_healthy = all(v == "ok" or v == "ready" or v == "loaded" or v == "not_loaded" for v in checks.values())
    status_code = 200 if all_healthy else 503
    return Response(
        content=__import__("json").dumps({"status": "ready" if all_healthy else "degraded", "checks": checks}),
        media_type="application/json",
        status_code=status_code,
    )


@router.get("/metrics")
def metrics() -> Response:
    return Response(content=render_metrics(), media_type=METRICS_CONTENT_TYPE)
