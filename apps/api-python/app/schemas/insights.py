from pydantic import BaseModel, Field


class InsightQuery(BaseModel):
    window_days: int = Field(default=30, ge=1, le=365)


class InsightResponse(BaseModel):
    summary: str
    risk_level: str
    opportunities: list[str]
    recommended_actions: list[str]
    evidence_refs: list[str]
