from fastapi import APIRouter, Depends, HTTPException

from app.core.access_control import AccessContext, require_insight_access
from app.core.dependencies import get_insight_service
from app.schemas.insights import InsightQuery, InsightResponse
from app.services.insight_service import InsightService

router = APIRouter()


@router.post("/insights/accounts/{account_id}", response_model=InsightResponse)
def generate_account_insight(
    account_id: str,
    payload: InsightQuery,
    insight_service: InsightService = Depends(get_insight_service),
    access_context: AccessContext = Depends(require_insight_access),
) -> InsightResponse:
    try:
        return insight_service.generate_account_insight(
            account_id=account_id,
            window_days=payload.window_days,
            tenant_id=access_context.tenant_id,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
