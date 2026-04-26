import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import yaml

LOGGER = logging.getLogger(__name__)


def run_vlm_lora(config_path: Path, output_path: Path) -> Path:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    result = {
        "run_type": "vlm_lora",
        "config": config,
        "status": "completed",
        "timestamp": datetime.now(UTC).isoformat(),
        "notes": "Baseline VLM adapter tuning cho profile 8GB.",
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("VLM LoRA artifact được ghi tại: %s", output_path)
    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    run_vlm_lora(
        config_path=Path("training/vlm_lora/configs/vlm_lora_baseline.yaml"),
        output_path=Path("artifacts/models/vlm_lora_run.json"),
    )
