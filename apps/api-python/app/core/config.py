import logging
import sys
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    app_name: str = "AegisAI Enterprise Copilot API"
    environment: str = "dev"
    strict_mode: bool = True
    auth_required: bool = True
    default_context_scope: str = "internal"
    preload_rag: bool = True
    preload_llm: bool = True
    embedding_model: str = "all-MiniLM-L6-v2"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    _validate_production_safety(settings)
    return settings


def _validate_production_safety(settings: Settings) -> None:
    if settings.environment in ("production", "prod", "staging"):
        if not settings.auth_required:
            logger.critical("AUTH_REQUIRED=false is forbidden in %s environment.", settings.environment)
            print(f"[FATAL] auth_required=false is unsafe in {settings.environment} environment.", file=sys.stderr)
            sys.exit(1)
        if settings.strict_mode is False:
            logger.critical("STRICT_MODE=false is forbidden in %s environment.", settings.environment)
            print(f"[FATAL] strict_mode=false is unsafe in {settings.environment} environment.", file=sys.stderr)
            sys.exit(1)
        logger.info("Production safety validation passed.")
