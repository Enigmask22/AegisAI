"""Text chunking strategies for RAG document processing.

Provides character-based and sentence-aware chunking with configurable
overlap. Sentence-aware mode preserves semantic boundaries and is
recommended for natural language documents.
"""

import re


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100,
               sentence_aware: bool = True) -> list[str]:
    """Split text into overlapping chunks.

    Args:
        text: Input text to chunk.
        chunk_size: Target max characters per chunk.
        overlap: Number of overlapping characters between consecutive chunks.
        sentence_aware: If True, split at sentence boundaries near chunk_size
            instead of mid-sentence. Falls back to character split for
            texts without sentence delimiters.

    Returns:
        List of chunk strings (never empty if text is non-empty).
    """
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    if not text.strip():
        return []

    if sentence_aware:
        try:
            return _sentence_aware_chunk(text, chunk_size, overlap)
        except Exception:
            pass

    return _fixed_chunk(text, chunk_size, overlap)


def _fixed_chunk(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Character-based chunking — fast, predictable."""
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = end - overlap
    return [chunk for chunk in chunks if chunk]


_SENTENCE_PATTERN = re.compile(
    r"(?<=[.!?;:\n])\s+(?=[A-ZÀÁẢÃẠÂẦẤẨẪẬĂẰẮẲẴẶĐÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰ])",
)


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences using Vietnamese-aware regex."""
    raw = _SENTENCE_PATTERN.split(text)
    # Re-join: the pattern splits at boundaries, producing [sentence, delimiter, sentence, ...]
    # but the delimiter is consumed by the lookbehind, so we just filter blanks.
    sentences = [s.strip() for s in raw if s.strip()]
    return sentences if sentences else [text]


def _sentence_aware_chunk(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Group sentences into chunks near chunk_size without breaking mid-sentence."""
    sentences = _split_sentences(text)
    if len(sentences) <= 1:
        return _fixed_chunk(text, chunk_size, overlap)

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    overlap_sentences: list[str] = []

    for sent in sentences:
        sent_len = len(sent)

        if current_len + sent_len > chunk_size and current:
            # Finalize current chunk
            chunks.append(" ".join(current))
            # Keep last N sentences for overlap
            overlap_chars = 0
            overlap_sentences = []
            for s in reversed(current):
                if overlap_chars >= overlap:
                    break
                overlap_sentences.insert(0, s)
                overlap_chars += len(s) + 1
            current = list(overlap_sentences)
            current_len = overlap_chars

        current.append(sent)
        current_len += sent_len + 1  # +1 for space

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if c]
