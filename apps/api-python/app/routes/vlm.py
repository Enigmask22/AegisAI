from fastapi import APIRouter, Depends

from app.core.access_control import AccessContext, require_vlm_access
from app.core.dependencies import get_vlm_service
from app.schemas.vlm import VlmAnalyzeRequest, VlmAnalyzeResponse
from app.services.vlm_service import VlmService

router = APIRouter()


@router.post("/vlm/analyze", response_model=VlmAnalyzeResponse)
def analyze_document(
    payload: VlmAnalyzeRequest,
    vlm_service: VlmService = Depends(get_vlm_service),
    access_context: AccessContext = Depends(require_vlm_access),
) -> VlmAnalyzeResponse:
    return vlm_service.analyze(payload=payload, tenant_id=access_context.tenant_id)
