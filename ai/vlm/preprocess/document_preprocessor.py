from pathlib import Path


def preprocess_document(image_or_pdf: str) -> str:
    candidate = Path(image_or_pdf)
    suffix = candidate.suffix.lower()

    if suffix == ".pdf":
        return "[OCR] PDF document parsed ở chế độ lightweight cho profile 8GB."
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return "[OCR] Image text extracted từ screenshot/document image."
    return "[OCR] Input được xử lý dưới dạng chuỗi văn bản mô phỏng."
