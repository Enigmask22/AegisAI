from dataclasses import dataclass


@dataclass(frozen=True)
class PlanStep:
    name: str
    detail: str


@dataclass(frozen=True)
class ExecutionPlan:
    steps: list[PlanStep]
