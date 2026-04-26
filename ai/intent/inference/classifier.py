from dataclasses import dataclass


@dataclass(frozen=True)
class IntentPrediction:
    intent: str
    score: float
    route_target: str
