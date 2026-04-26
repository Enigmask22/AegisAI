from fastapi import APIRouter, Depends

from app.core.access_control import AccessContext, require_intent_access
from app.core.dependencies import get_intent_service
from app.schemas.intent import IntentRequest, IntentResponse
from app.services.intent_service import IntentService

router = APIRouter()


@router.post("/intent/classify", response_model=IntentResponse)
def classify_intent(
    payload: IntentRequest,
    intent_service: IntentService = Depends(get_intent_service),
    access_context: AccessContext = Depends(require_intent_access),
) -> IntentResponse:
    return intent_service.classify(text=payload.text, tenant_id=access_context.tenant_id)
