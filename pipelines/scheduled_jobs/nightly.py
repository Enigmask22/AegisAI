import logging
from pathlib import Path

from pipelines.feature_store.build_account_signals import build_account_signals
from pipelines.indexing.build_index import build_index
from pipelines.ingestion.run_ingestion import run_ingestion

LOGGER = logging.getLogger(__name__)


def run_nightly_pipeline() -> None:
    artifacts_root = Path("artifacts")
    raw_paths = run_ingestion(output_dir=artifacts_root / "raw")
    build_account_signals(
        input_file=raw_paths["accounts"],
        output_file=artifacts_root / "features" / "account_signals.json",
    )
    build_index(
        docs_file=raw_paths["documents"],
        output_file=artifacts_root / "index" / "knowledge_chunks.json",
    )
    LOGGER.info("Nightly pipeline hoàn tất.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    run_nightly_pipeline()
