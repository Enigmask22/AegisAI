import json
import logging
from collections import Counter, defaultdict
from pathlib import Path

LOGGER = logging.getLogger(__name__)


SYNTHETIC_DATASET = [
    {"text": "Need pricing and feature comparison", "intent_label": "product_question"},
    {"text": "Contract clause about renewal period", "intent_label": "contract_issue"},
    {"text": "Urgent incident on production dashboard", "intent_label": "support_escalation"},
    {"text": "Follow up next deal stage", "intent_label": "sales_follow_up"},
]


def _tokenize(text: str) -> list[str]:
    return [token.strip(".,!?;:").lower() for token in text.split() if token.strip(".,!?;:")]


def train_intent_keyword_model(output_file: Path) -> Path:
    token_counter_by_intent: dict[str, Counter[str]] = defaultdict(Counter)

    for row in SYNTHETIC_DATASET:
        intent = row["intent_label"]
        token_counter_by_intent[intent].update(_tokenize(row["text"]))

    model_payload = {
        intent: [token for token, _freq in counter.most_common(6)]
        for intent, counter in token_counter_by_intent.items()
    }

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(model_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("Intent keyword model được ghi tại: %s", output_file)
    return output_file


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    train_intent_keyword_model(Path("artifacts/models/intent_keyword_model.json"))
