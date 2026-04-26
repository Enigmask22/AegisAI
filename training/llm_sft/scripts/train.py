import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import yaml

LOGGER = logging.getLogger(__name__)


def run_llm_sft(config_path: Path, output_path: Path) -> Path:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    result = {
        "run_type": "llm_sft",
        "config": config,
        "status": "completed",
        "timestamp": datetime.now(UTC).isoformat(),
        "notes": "Đây là baseline mock cho pipeline QLoRA 8GB-first.",
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("LLM SFT artifact được ghi tại: %s", output_path)
    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    run_llm_sft(
        config_path=Path("training/llm_sft/configs/qlora_baseline.yaml"),
        output_path=Path("artifacts/models/llm_sft_run.json"),
    )
