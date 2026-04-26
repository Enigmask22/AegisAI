from functools import lru_cache

from app.core.config import get_settings
from app.services.chat_service import ChatService
from app.services.insight_service import InsightService
from app.services.intent_service import IntentService
from app.services.llm_service import LLMService, get_llm_service
from app.services.rag_service import RagService
from app.services.vlm_service import VlmService


@lru_cache
def get_rag_service() -> RagService:
    return RagService()


@lru_cache
def get_intent_service() -> IntentService:
    return IntentService()


@lru_cache
def get_insight_service() -> InsightService:
    return InsightService()


@lru_cache
def get_vlm_service() -> VlmService:
    return VlmService()


@lru_cache
def get_llm_service_singleton() -> LLMService:
    return get_llm_service()


@lru_cache
def get_chat_service() -> ChatService:
    settings = get_settings()
    return ChatService(
        rag_service=get_rag_service(),
        intent_service=get_intent_service(),
        llm_service=get_llm_service_singleton(),
        strict_mode=settings.strict_mode,
    )
