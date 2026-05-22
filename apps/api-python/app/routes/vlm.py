from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.core.access_control import AccessContext, require_vlm_access
from app.core.dependencies import get_vlm_service
from app.schemas.vlm import VlmAnalyzeResponse
from app.services.vlm_service import VlmService

router = APIRouter()


@router.post("/vlm/analyze", response_model=VlmAnalyzeResponse)
async def analyze_document(
    file: UploadFile = File(...),
    question: str = Form(default=""),
    vlm_service: VlmService = Depends(get_vlm_service),
    access_context: AccessContext = Depends(require_vlm_access),
) -> VlmAnalyzeResponse:
    return await vlm_service.analyze(
        file=file,
        question=question,
        tenant_id=access_context.tenant_id,
    )
