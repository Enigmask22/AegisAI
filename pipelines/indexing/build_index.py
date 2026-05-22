import json
import logging
from pathlib import Path

from ai.rag.chunking.chunker import chunk_text

LOGGER = logging.getLogger(__name__)

REQUIRED_DOC_FIELDS = frozenset({"source_id", "content", "access_scope", "tenant_id"})


def build_index(docs_file: Path, output_file: Path, chunk_size: int = 800) -> Path:
    rows = json.loads(docs_file.read_text(encoding="utf-8"))
    indexed: list[dict[str, str | int | bool | float]] = []

    for row in rows:
        missing = REQUIRED_DOC_FIELDS - {k for k, v in row.items() if v}
        if missing:
            LOGGER.warning("Document %s missing fields %s — skipping.", row.get("source_id", "?"), missing)
            continue

        chunks = chunk_text(row["content"], chunk_size=chunk_size, overlap=30)
        for index, chunk in enumerate(chunks):
            indexed.append(
                {
                    "chunk_id": f"{row['source_id']}::{index}",
                    "source_id": row["source_id"],
                    "content": chunk,
                    "access_scope": row["access_scope"],
                    "tenant_id": row.get("tenant_id", "global"),
                    "source_version": row.get("source_version", ""),
                    "pii_masked": row.get("pii_masked", False),
                    "content_checksum": row.get("content_checksum", ""),
                    "ingested_at": row.get("ingested_at", 0.0),
                }
            )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(indexed, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("Built index: %d chunks from %d documents at %s.", len(indexed), len(rows), output_file)
    return output_file


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    build_index(
        docs_file=Path("artifacts/raw/knowledge_docs.json"),
        output_file=Path("artifacts/index/knowledge_chunks.json"),
    )
