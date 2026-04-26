from fastapi import APIRouter, Response

from app.core.metrics import METRICS_CONTENT_TYPE, render_metrics

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/metrics")
def metrics() -> Response:
    return Response(content=render_metrics(), media_type=METRICS_CONTENT_TYPE)
