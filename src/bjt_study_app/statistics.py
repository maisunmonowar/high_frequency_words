"""Report-card statistics derived from append-only study events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Sequence

from .cards import Card
from .scheduler import ReviewScheduler
from .settings import DailyGoals
from .study_log import StudyLog


@dataclass(frozen=True)
class StudySummary:
    daily_reviews: int
    weekly_reviews: int
    answer_accuracy: float | None
    study_minutes: int
    study_streak: int
    due_count: int
    saved_count: int
    new_count: int
    mastered_count: int
    struggling_count: int
    daily_review_goal: int
    daily_review_progress: float
    daily_minutes_goal: int
    daily_minutes_progress: float


@dataclass(frozen=True)
class CardProgress:
    card: Card
    review_count: int
    recent_accuracy: float | None
    rating_history: tuple[str, ...]
    last_reviewed_at: datetime | None
    state: str


class StudyStatistics:
    def __init__(
        self,
        study_log: StudyLog,
        daily_goals: DailyGoals | None = None,
    ) -> None:
        self.study_log = study_log
        self.daily_goals = daily_goals or DailyGoals()

    def summary(
        self,
        cards: Sequence[Card],
        now: datetime | None = None,
    ) -> StudySummary:
        current_time = now or datetime.now(timezone.utc)
        if current_time.tzinfo is None:
            raise ValueError("The report time must include a timezone.")
        current_time = current_time.astimezone(timezone.utc)

        events = self.study_log.events()
        card_ids = {card.id for card in cards}
        cards_by_id = {card.id: card for card in cards}

        review_events = [
            event for event in events
            if event["type"] == "rating" and event["card_id"] in card_ids
        ]
        today = current_time.date()
        week_start = today - timedelta(days=6)
        daily_reviews = sum(
            self._timestamp(event).date() == today for event in review_events
        )
        weekly_reviews = sum(
            week_start <= self._timestamp(event).date() <= today
            for event in review_events
        )

        answer_events = [
            event for event in events
            if event["type"] == "answer" and event["card_id"] in card_ids
        ]
        answered = 0
        correct = 0
        for event in answer_events:
            card = cards_by_id[event["card_id"]]
            value = event["value"]
            if isinstance(value, bool):
                answered += 1
                correct += int(value)
            elif type(value) is int and 0 <= value < len(card.choices):
                answered += 1
                correct += int(value == card.answer_index)
        answer_accuracy = correct / answered if answered else None

        activity_events = [
            event for event in events
            if event["type"] in {"shown", "answer", "rating"}
            and event["card_id"] in card_ids
        ]
        study_minutes = self._study_minutes(activity_events)
        study_streak = self._study_streak(review_events, current_time)

        states = ReviewScheduler(self.study_log).states(cards, events)
        card_states = self.study_log.states()
        active_cards = [
            card for card in cards
            if card_states.get(card.id, "active") == "active"
        ]
        due_count = sum(
            states[card.id].due_at is not None
            and states[card.id].due_at <= current_time
            for card in active_cards
        )
        saved_count = len(self.study_log.saved_card_ids() & card_ids)
        new_count = sum(
            states[card.id].phase == "new" for card in active_cards
        )
        mastered_count = sum(
            states[card.id].phase == "review"
            and states[card.id].repetitions >= 2
            for card in active_cards
        )

        recent_ratings: dict[str, list[str]] = {}
        for event in sorted(review_events, key=lambda item: self._timestamp(item)):
            ratings = recent_ratings.setdefault(event["card_id"], [])
            ratings.append(event["value"] if isinstance(event["value"], str) else "")
        struggling_count = sum(
            states[card.id].phase == "learning"
            or any(rating in {"again", "hard"} for rating in recent_ratings.get(card.id, [])[-3:])
            for card in active_cards
        )

        return StudySummary(
            daily_reviews=daily_reviews,
            weekly_reviews=weekly_reviews,
            answer_accuracy=answer_accuracy,
            study_minutes=study_minutes,
            study_streak=study_streak,
            due_count=due_count,
            saved_count=saved_count,
            new_count=new_count,
            mastered_count=mastered_count,
            struggling_count=struggling_count,
            daily_review_goal=self.daily_goals.reviews,
            daily_review_progress=(
                min(1.0, daily_reviews / self.daily_goals.reviews)
                if self.daily_goals.reviews > 0
                else 1.0
            ),
            daily_minutes_goal=self.daily_goals.minutes,
            daily_minutes_progress=(
                min(1.0, study_minutes / self.daily_goals.minutes)
                if self.daily_goals.minutes > 0
                else 1.0
            ),
        )

    def card_progress(
        self,
        cards: Sequence[Card],
        *,
        now: datetime | None = None,
        sort_by: str = "term",
        state_filter: str | None = None,
    ) -> list[CardProgress]:
        if sort_by not in {"term", "reviews", "accuracy", "last-reviewed", "state"}:
            raise ValueError("Unknown card-progress sort option.")
        current_time = now or datetime.now(timezone.utc)
        if current_time.tzinfo is None:
            raise ValueError("The report time must include a timezone.")
        current_time = current_time.astimezone(timezone.utc)
        events = self.study_log.events()
        cards_by_id = {card.id: card for card in cards}
        states = ReviewScheduler(self.study_log).states(cards, events)
        study_states = self.study_log.states()

        result: list[CardProgress] = []
        for card in cards:
            card_events = [
                event for event in events
                if event["card_id"] == card.id
            ]
            ratings = [
                event["value"] for event in card_events
                if event["type"] == "rating"
                and isinstance(event["value"], str)
            ]
            rating_events = [
                event for event in card_events
                if event["type"] == "rating"
            ]
            rating_events.sort(key=lambda event: self._timestamp(event))
            ratings = [
                event["value"] for event in rating_events
                if isinstance(event["value"], str)
            ]

            answer_events = [
                event for event in card_events
                if event["type"] == "answer"
            ]
            recent_answers = answer_events[-10:]
            correct = 0
            answered = 0
            for event in recent_answers:
                value = event["value"]
                if isinstance(value, bool):
                    answered += 1
                    correct += int(value)
                elif type(value) is int and 0 <= value < len(card.choices):
                    answered += 1
                    correct += int(value == card.answer_index)

            timestamps = [
                self._timestamp(event)
                for event in card_events
                if event["type"] == "rating"
            ]
            phase = states[card.id].phase
            if study_states.get(card.id) in {"known", "suspended"}:
                state = study_states[card.id]
            elif phase == "new":
                state = "new"
            elif states[card.id].due_at is not None and states[card.id].due_at <= current_time:
                state = "due"
            else:
                state = phase

            result.append(CardProgress(
                card=card,
                review_count=states[card.id].review_count,
                recent_accuracy=correct / answered if answered else None,
                rating_history=tuple(ratings[-10:]),
                last_reviewed_at=max(timestamps) if timestamps else None,
                state=state,
            ))
        if state_filter is not None:
            result = [item for item in result if item.state == state_filter]

        if sort_by == "reviews":
            result.sort(key=lambda item: (-item.review_count, item.card.term))
        elif sort_by == "accuracy":
            result.sort(key=lambda item: (
                item.recent_accuracy is None,
                -(item.recent_accuracy if item.recent_accuracy is not None else 0.0),
                item.card.term,
            ))
        elif sort_by == "last-reviewed":
            result.sort(key=lambda item: (
                item.last_reviewed_at is None,
                -(item.last_reviewed_at.timestamp() if item.last_reviewed_at is not None else 0.0),
                item.card.term,
            ))
        elif sort_by == "state":
            result.sort(key=lambda item: (item.state, item.card.term))
        else:
            result.sort(key=lambda item: item.card.term)
        return result

    def difficult_cards(
        self,
        cards: Sequence[Card],
        limit: int = 10,
    ) -> list[CardProgress]:
        progress = self.card_progress(cards)
        ranked = [
            item for item in progress
            if item.review_count > 0
            and (
                item.recent_accuracy is not None and item.recent_accuracy < 0.7
                or any(rating in {"again", "hard"} for rating in item.rating_history[-3:])
            )
        ]
        ranked.sort(key=lambda item: (
            item.recent_accuracy if item.recent_accuracy is not None else 1.0,
            -item.review_count,
            item.card.term,
        ))
        return ranked[:limit]

    def aced_cards(
        self,
        cards: Sequence[Card],
        limit: int = 10,
    ) -> list[CardProgress]:
        progress = self.card_progress(cards)
        ranked = [
            item for item in progress
            if item.review_count > 0
            and (
                item.recent_accuracy is not None
                and item.recent_accuracy >= 0.8
                and all(rating in {"good", "easy"} for rating in item.rating_history[-3:])
            )
        ]
        ranked.sort(key=lambda item: (
            -(item.recent_accuracy if item.recent_accuracy is not None else 0.0),
            -item.review_count,
            item.card.term,
        ))
        return ranked[:limit]

    @staticmethod
    def _study_minutes(events: Sequence[dict[str, object]]) -> int:
        timestamps = sorted(
            StudyStatistics._timestamp(event)
            for event in events
            if isinstance(event.get("timestamp"), str)
        )
        if not timestamps:
            return 0

        seconds = 0
        previous = timestamps[0]
        for timestamp in timestamps[1:]:
            gap = (timestamp - previous).total_seconds()
            if 0 < gap <= 30 * 60:
                seconds += gap
            previous = timestamp
        return int(seconds // 60)

    @staticmethod
    def _study_streak(
        review_events: Sequence[dict[str, object]],
        now: datetime,
    ) -> int:
        review_dates = {
            StudyStatistics._timestamp(event).date()
            for event in review_events
        }
        if not review_dates:
            return 0

        latest = now.date()
        if latest not in review_dates:
            latest -= timedelta(days=1)
        if latest not in review_dates:
            return 0

        streak = 0
        while latest in review_dates:
            streak += 1
            latest -= timedelta(days=1)
        return streak

    @staticmethod
    def _timestamp(event: dict[str, object]) -> datetime:
        value = event["timestamp"]
        if not isinstance(value, str):
            raise ValueError("A study event must have a timestamp.")
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("A study event has an invalid timestamp.") from error
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return timestamp.astimezone(timezone.utc)
