"""SM-2 review scheduling and due-card selection."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Sequence

from .cards import Card
from .study_log import StudyLog


_QUALITY = {"again": 1, "hard": 3, "good": 4, "easy": 5}


@dataclass(frozen=True)
class ScheduleState:
    card_id: str
    phase: str
    repetitions: int
    ease_factor: float
    interval: timedelta
    due_at: datetime | None
    last_reviewed_at: datetime | None
    review_count: int


class ReviewScheduler:
    def __init__(self, study_log: StudyLog, daily_new_limit: int = 20) -> None:
        if daily_new_limit < 0:
            raise ValueError("The daily new-card limit cannot be negative.")
        self.study_log = study_log
        self.daily_new_limit = daily_new_limit

    def states(
        self,
        cards: Sequence[Card],
        events: Sequence[dict[str, object]] | None = None,
    ) -> dict[str, ScheduleState]:
        events_by_card: dict[str, list[dict[str, object]]] = defaultdict(list)
        card_ids = {card.id for card in cards}
        for event in events if events is not None else self.study_log.events():
            if event["type"] == "rating" and event["card_id"] in card_ids:
                events_by_card[event["card_id"]].append(event)

        result: dict[str, ScheduleState] = {}
        for card in cards:
            ratings = sorted(
                events_by_card[card.id],
                key=lambda event: self._timestamp(event),
            )
            result[card.id] = self._calculate_state(card.id, ratings)
        return result

    def due_cards(
        self,
        cards: Sequence[Card],
        now: datetime | None = None,
    ) -> list[Card]:
        current_time = now or datetime.now(timezone.utc)
        if current_time.tzinfo is None:
            raise ValueError("The scheduling time must include a timezone.")

        events = self.study_log.events()
        states = self.states(cards, events)
        active_states = self.study_log.states()
        active_cards = [
            card for card in cards
            if active_states.get(card.id, "active") == "active"
        ]
        due_reviews = [
            card
            for card in active_cards
            if states[card.id].phase != "new"
            and states[card.id].due_at is not None
            and states[card.id].due_at <= current_time
        ]
        review_order = self.study_log.order_cards(due_reviews)
        order_position = {card.id: index for index, card in enumerate(review_order)}
        due_reviews.sort(
            key=lambda card: (states[card.id].due_at, order_position[card.id])
        )

        first_reviews: dict[str, datetime] = {}
        active_ids = {card.id for card in active_cards}
        for event in events:
            card_id = event["card_id"]
            if event["type"] != "rating" or card_id not in active_ids:
                continue
            timestamp = self._timestamp(event)
            if card_id not in first_reviews or timestamp < first_reviews[card_id]:
                first_reviews[card_id] = timestamp
        today = current_time.astimezone(timezone.utc).date()
        reviewed_today = {
            card_id
            for card_id, timestamp in first_reviews.items()
            if timestamp.astimezone(timezone.utc).date() == today
        }
        remaining_new = max(0, self.daily_new_limit - len(reviewed_today))
        new_cards = [
            card for card in active_cards if states[card.id].phase == "new"
        ]
        prioritized_new = self.study_log.order_cards(new_cards)
        return due_reviews + prioritized_new[:remaining_new]

    @classmethod
    def _calculate_state(
        cls,
        card_id: str,
        events: Sequence[dict[str, object]],
    ) -> ScheduleState:
        repetitions = 0
        ease_factor = 2.5
        interval = timedelta(0)
        due_at: datetime | None = None
        last_reviewed_at: datetime | None = None
        phase = "new"

        for event in events:
            rating = event["value"]
            if not isinstance(rating, str) or rating not in _QUALITY:
                raise ValueError(f"Invalid rating for card '{card_id}'.")
            quality = _QUALITY[rating]
            reviewed_at = cls._timestamp(event)
            last_reviewed_at = reviewed_at

            if quality < 3:
                repetitions = 0
                interval = timedelta(minutes=10)
                phase = "learning"
            else:
                if repetitions == 0:
                    interval = timedelta(days=1)
                elif repetitions == 1:
                    interval = timedelta(days=6)
                else:
                    interval = timedelta(days=max(1, round(interval.days * ease_factor)))
                repetitions += 1
                phase = "learning" if repetitions < 2 else "review"

            ease_factor = max(
                1.3,
                ease_factor
                + 0.1
                - (5 - quality) * (0.08 + (5 - quality) * 0.02),
            )
            due_at = reviewed_at + interval

        return ScheduleState(
            card_id=card_id,
            phase=phase,
            repetitions=repetitions,
            ease_factor=ease_factor,
            interval=interval,
            due_at=due_at,
            last_reviewed_at=last_reviewed_at,
            review_count=len(events),
        )

    @staticmethod
    def _timestamp(event: dict[str, object]) -> datetime:
        value = event["timestamp"]
        if not isinstance(value, str):
            raise ValueError("A review event must have a timestamp.")
        try:
            timestamp = datetime.fromisoformat(value)
        except ValueError as error:
            raise ValueError("A review event has an invalid timestamp.") from error
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return timestamp
