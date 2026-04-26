from pydantic import BaseModel, Field


class VlmAnalyzeRequest(BaseModel):
    image_or_pdf: str = Field(..., min_length=3)
    question: str = Field(..., min_length=3)


class VlmAnalyzeResponse(BaseModel):
    extracted_text: str
    answer: str
    bbox_refs: list[str] | None = None
    confidence: float = Field(..., ge=0.0, le=1.0)
