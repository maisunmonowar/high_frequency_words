"""Local persistent study goals."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DailyGoals:
    reviews: int = 20
    minutes: int = 30


class GoalSettings:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> DailyGoals:
        if not self.path.exists():
            return DailyGoals()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError("Invalid study goal settings.") from error
        if not isinstance(data, dict):
            raise ValueError("Invalid study goal settings.")
        reviews = data.get("reviews", 20)
        minutes = data.get("minutes", 30)
        if (
            type(reviews) is not int
            or reviews < 0
            or type(minutes) is not int
            or minutes < 0
        ):
            raise ValueError("Daily goal values must be non-negative integers.")
        return DailyGoals(reviews=reviews, minutes=minutes)

    def save(self, goals: DailyGoals) -> None:
        if goals.reviews < 0 or goals.minutes < 0:
            raise ValueError("Daily goal values must be non-negative.")
        self.path.write_text(
            json.dumps(
                {"reviews": goals.reviews, "minutes": goals.minutes},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
