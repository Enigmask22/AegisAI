from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.metrics import record_http_request
from app.routes import chat, health, insights, intent, vlm
from app.routes import documents


@asynccontextmanager
async def lifespan(application: FastAPI):
    configure_logging()
    settings = get_settings()

    import torch
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        vram_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
        print(f"[AegisAI] GPU: {gpu_name} ({vram_gb:.1f} GB VRAM)")
    else:
        print("[AegisAI] GPU: NONE (running on CPU — expect slow inference)")

    print(f"[AegisAI] Starting in {settings.environment} mode (auth={'on' if settings.auth_required else 'OFF'})")

    # Preload embedding model at startup to avoid cold-start on first request
    if settings.preload_rag:
        import logging
        _logger = logging.getLogger(__name__)
        _t0 = perf_counter()
        try:
            from app.core.dependencies import get_rag_service
            get_rag_service()
            _logger.info("RagService preloaded in %.1fs", perf_counter() - _t0)
        except Exception as exc:
            _logger.warning("RagService preload failed (non-fatal): %s", exc)

    # Preload LLM at startup if configured
    if settings.preload_llm:
        import logging
        _logger = logging.getLogger(__name__)
        _t0 = perf_counter()
        try:
            from app.services.llm_service import get_llm_service
            llm = get_llm_service()
            if not llm.is_ready:
                llm.startup()
            _logger.info("LLM preloaded in %.1fs", perf_counter() - _t0)
        except Exception as exc:
            _logger.warning("LLM preload failed (non-fatal): %s", exc)

    yield
    try:
        from app.services.llm_service import get_llm_service
        llm = get_llm_service()
        if llm.is_ready:
            llm.shutdown()
    except Exception:
        pass


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="AegisAI Enterprise Copilot API",
        lifespan=lifespan,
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
    application.include_router(documents.router, prefix="/api/v1", tags=["documents"])
    return application


app = create_app()
