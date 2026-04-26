from time import perf_counter

from fastapi import FastAPI, Request

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.metrics import record_http_request
from app.routes import chat, health, insights, intent, vlm


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="AegisAI Enterprise Copilot API",
    )

    @application.middleware("http")
    async def metrics_middleware(request: Request, call_next):
        start_time = perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            elapsed_seconds = perf_counter() - start_time
            record_http_request(
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                duration_seconds=elapsed_seconds,
            )

    application.include_router(health.router, prefix="/api/v1", tags=["health"])
    application.include_router(insights.router, prefix="/api/v1", tags=["insights"])
    application.include_router(chat.router, prefix="/api/v1", tags=["chat"])
    application.include_router(intent.router, prefix="/api/v1", tags=["intent"])
    application.include_router(vlm.router, prefix="/api/v1", tags=["vlm"])
    return application


app = create_app()
