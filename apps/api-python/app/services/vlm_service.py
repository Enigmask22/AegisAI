from ai.vlm.inference.analyzer import analyze_document_question
from ai.vlm.preprocess.document_preprocessor import preprocess_document
from app.schemas.vlm import VlmAnalyzeRequest, VlmAnalyzeResponse


class VlmService:
    def analyze(self, payload: VlmAnalyzeRequest, tenant_id: str) -> VlmAnalyzeResponse:
        extracted_text = preprocess_document(payload.image_or_pdf)
        answer, bbox_refs, confidence = analyze_document_question(
            extracted_text=extracted_text,
            question=payload.question,
        )
        _ = tenant_id
        return VlmAnalyzeResponse(
            extracted_text=extracted_text,
            answer=answer,
            bbox_refs=bbox_refs,
            confidence=confidence,
        )
