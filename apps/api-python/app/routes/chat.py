from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.access_control import AccessContext, require_chat_access
from app.core.dependencies import get_chat_service
from app.schemas.chat import ChatQueryRequest, ChatQueryResponse
from app.services.chat_service import ChatService

router = APIRouter()


@router.post("/chat/query", response_model=ChatQueryResponse)
def query_chat(
    payload: ChatQueryRequest,
    chat_service: ChatService = Depends(get_chat_service),
    access_context: AccessContext = Depends(require_chat_access),
) -> ChatQueryResponse:
    return chat_service.query(payload=payload, tenant_id=access_context.tenant_id)


@router.post("/chat/query/stream")
def query_chat_stream(
    payload: ChatQueryRequest,
    chat_service: ChatService = Depends(get_chat_service),
    access_context: AccessContext = Depends(require_chat_access),
) -> StreamingResponse:
    return StreamingResponse(
        chat_service.query_stream(payload=payload, tenant_id=access_context.tenant_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
