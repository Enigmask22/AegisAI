import json
import logging
from pathlib import Path

from ai.rag.chunking.chunker import chunk_text

LOGGER = logging.getLogger(__name__)


def build_index(docs_file: Path, output_file: Path, chunk_size: int = 180) -> Path:
    rows = json.loads(docs_file.read_text(encoding="utf-8"))
    indexed: list[dict[str, str | int]] = []

    for row in rows:
        chunks = chunk_text(row["content"], chunk_size=chunk_size, overlap=30)
        for index, chunk in enumerate(chunks):
            indexed.append(
                {
                    "chunk_id": f"{row['source_id']}::{index}",
                    "source_id": row["source_id"],
                    "content": chunk,
                    "access_scope": row["access_scope"],
                }
            )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(indexed, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("Đã build embedding index mock tại: %s", output_file)
    return output_file


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    build_index(
        docs_file=Path("artifacts/raw/knowledge_docs.json"),
        output_file=Path("artifacts/index/knowledge_chunks.json"),
    )
