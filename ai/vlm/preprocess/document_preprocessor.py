"""Document preprocessor for VLM pipeline.

Extracts text from PDF/image files. For images, uses OCR text extraction
when available; for PDFs, uses PyPDF2.
"""

import io
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def preprocess_document(file_path: str) -> str:
    """Extract text from a document file for downstream VLM analysis.

    Args:
        file_path: Path to the document file (PDF, image, or text).

    Returns:
        Extracted text content.
    """
    path = Path(file_path)
    if not path.exists():
        # Fallback for virtual paths — treat as text reference
        logger.warning("File not found: %s, treating as text reference.", file_path)
        return f"[Document reference: {path.name}]"

    suffix = path.suffix.lower()

    if suffix == ".pdf":
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(str(path))
            pages = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)
            content = "\n".join(pages)
            logger.info("PDF extracted: %d pages, %d chars.", len(pages), len(content))
            return content if content.strip() else f"[PDF has no extractable text: {path.name}]"
        except Exception as exc:
            logger.error("PDF extraction failed for %s: %s", path, exc)
            return f"[PDF extraction error: {path.name}]"

    if suffix in {".txt", ".md", ".json", ".csv"}:
        content = path.read_text(encoding="utf-8", errors="replace")
        return content

    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        return f"[Image: {path.name} — OCR text extraction not available. Install pytesseract for image OCR.]"

    # Unknown type — try as text
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return f"[Unsupported file: {path.name}]"
