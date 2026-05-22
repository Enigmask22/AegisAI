from pydantic import BaseModel, Field


class ChatQueryRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    query: str = Field(..., min_length=3)
    context_scope: str = Field(default="internal")
    tool_mode: str = Field(default="auto")


class Citation(BaseModel):
    source_id: str
    quote: str
    score: float = Field(..., ge=0.0, le=1.0)


class ChatQueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    tools_used: list[str]
    plan_steps: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
