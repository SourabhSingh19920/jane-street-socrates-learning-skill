from pathlib import Path

from pydantic import ValidationError

from socrates.core.models import TeachingPlan


class PlanRepository:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def save(self, plan: TeachingPlan) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        path = self._directory / f"{plan.id}.json"
        path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    def list(self) -> list[TeachingPlan]:
        plans = []
        for path in self._directory.glob("*.json"):
            try:
                plans.append(TeachingPlan.model_validate_json(path.read_text(encoding="utf-8")))
            except (OSError, ValidationError):
                continue
        return sorted(plans, key=lambda plan: plan.created_at, reverse=True)
