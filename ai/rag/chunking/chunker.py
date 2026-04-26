def chunk_text(text: str, chunk_size: int = 200, overlap: int = 40) -> list[str]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size phải lớn hơn overlap")

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = end - overlap
    return [chunk for chunk in chunks if chunk]
