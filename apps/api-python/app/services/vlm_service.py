import logging
import tempfile
from pathlib import Path

from fastapi import UploadFile

from ai.vlm.inference.analyzer import analyze_document_question
from ai.vlm.preprocess.document_preprocessor import preprocess_document
from app.schemas.vlm import VlmAnalyzeResponse

logger = logging.getLogger(__name__)


class VlmService:
    async def analyze(self, file: UploadFile, question: str, tenant_id: str) -> VlmAnalyzeResponse:
        # Save uploaded file to temp dir for preprocessing
        suffix = Path(file.filename or "doc.pdf").suffix or ".pdf"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        try:
            extracted_text = preprocess_document(tmp_path)
            answer, bbox_refs, confidence = analyze_document_question(
                extracted_text=extracted_text,
                question=question,
            )
            _ = tenant_id
            logger.info("VLM analyzed %s (%d chars extracted) → answer %d chars, confidence=%.2f",
                         file.filename, len(extracted_text), len(answer), confidence)
            return VlmAnalyzeResponse(
                extracted_text=extracted_text[:5000],
                answer=answer,
                bbox_refs=bbox_refs,
                confidence=confidence,
            )
        finally:
            Path(tmp_path).unlink(missing_ok=True)
