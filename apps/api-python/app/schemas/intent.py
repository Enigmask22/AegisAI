from pydantic import BaseModel, Field


class IntentRequest(BaseModel):
    text: str = Field(..., min_length=2)


class IntentResponse(BaseModel):
    intent: str
    score: float = Field(..., ge=0.0, le=1.0)
    route_target: str
