from dataclasses import dataclass


@dataclass(frozen=True)
class IntentDatasetRow:
    text: str
    intent_label: str
    language: str
