"""Append-only persistence for study progress."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from random import Random, SystemRandom
from typing import Any
from uuid import uuid4

from .cards import Card

STUDY_STATES = {"active", "known", "suspended"}


class StudyLog:
    def __init__(
        self,
        path: str | Path,
        device_id: str | None = None,
    ) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        self.device_id = device_id

    def append(self, card_id: str, event_type: str, value: str | int | bool) -> None:
        event = {
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "card_id": card_id,
            "type": event_type,
            "value": value,
            "lamport": self.lamport_clock() + 1,
            "device_id": self.device_id,
        }
        with self.path.open("a", encoding="utf-8") as event_file:
            event_file.write(json.dumps(event, ensure_ascii=False) + "\n")

    def events(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        with self.path.open(encoding="utf-8") as event_file:
            for line_number, line in enumerate(event_file, start=1):
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"Invalid study event on line {line_number}.") from error
                self._validate_event(event, f"line {line_number}")
                result.append(event)
        return result

    def lamport_clock(self) -> int:
        clock = 0
        for event in self.events():
            value = event.get("lamport", 0)
            if type(value) is int and value >= 0:
                clock = max(clock, value)
        return clock

    def ordered_events(self) -> list[dict[str, Any]]:
        return sorted(
            self.events(),
            key=lambda event: (
                event.get("lamport", 0)
                if type(event.get("lamport")) is int
                else 0,
                event["timestamp"],
                event["event_id"],
            ),
        )

    @staticmethod
    def _validate_event(event: Any, context: str) -> None:
        if not isinstance(event, dict) or not {
            "event_id",
            "timestamp",
            "card_id",
            "type",
            "value",
        }.issubset(event):
            raise ValueError(f"Invalid study event ({context}).")
        if any(
            not isinstance(event[field], str) or not event[field].strip()
            for field in ("event_id", "timestamp", "card_id", "type")
        ) or not isinstance(event["value"], (str, int, bool)):
            raise ValueError(f"Invalid study event ({context}).")
        if "lamport" in event and (
            type(event["lamport"]) is not int or event["lamport"] < 0
        ):
            raise ValueError(f"Invalid Lamport clock ({context}).")
        if "device_id" in event and event["device_id"] is not None:
            if not isinstance(event["device_id"], str) or not event["device_id"].strip():
                raise ValueError(f"Invalid device ID ({context}).")

    def import_events(self, incoming_events: Sequence[dict[str, Any]]) -> int:
        """Append unseen events, preserving IDs and rejecting conflicting duplicates."""
        existing_by_id = {event["event_id"]: event for event in self.events()}
        incoming_by_id: dict[str, dict[str, Any]] = {}
        new_events: list[dict[str, Any]] = []

        for index, event in enumerate(incoming_events, start=1):
            self._validate_event(event, f"import item {index}")
            event_id = event["event_id"]
            previous = incoming_by_id.get(event_id, existing_by_id.get(event_id))
            if previous is not None:
                if previous != event:
                    raise ValueError(f"Conflicting study events share ID '{event_id}'.")
                continue
            incoming_by_id[event_id] = event
            new_events.append(event)

        if new_events:
            with self.path.open("a", encoding="utf-8") as event_file:
                event_file.writelines(
                    json.dumps(event, ensure_ascii=False) + "\n"
                    for event in new_events
                )
        return len(new_events)

    def order_cards(
        self,
        cards: Sequence[Card],
        *,
        randomizer: Random | None = None,
    ) -> list[Card]:
        """Prioritize less-seen, lower-mastery cards and shuffle equal priorities."""
        events = self.events()
        card_ids = {card.id for card in cards}
        shown_counts: Counter[str] = Counter()
        answer_counts: Counter[str] = Counter()
        rating_counts: Counter[str] = Counter()
        answer_scores: dict[str, list[float]] = defaultdict(list)
        rating_scores: dict[str, list[float]] = defaultdict(list)
        rating_values = {"again": 0.0, "hard": 1 / 3, "good": 2 / 3, "easy": 1.0}
        cards_by_id = {card.id: card for card in cards}

        for event in events:
            card_id = event["card_id"]
            if card_id not in card_ids:
                continue
            if event["type"] == "shown":
                shown_counts[card_id] += 1
            elif event["type"] == "answer":
                answer_counts[card_id] += 1
                answer = event["value"]
                card = cards_by_id[card_id]
                if isinstance(answer, bool):
                    answer_scores[card_id].append(float(answer))
                elif type(answer) is int and 0 <= answer < len(card.choices):
                    answer_scores[card_id].append(
                        float(answer == card.answer_index)
                    )
            elif event["type"] == "rating":
                rating_counts[card_id] += 1
                rating = event["value"]
                if isinstance(rating, str) and rating in rating_values:
                    rating_scores[card_id].append(rating_values[rating])

        priorities: dict[tuple[int, float], list[Card]] = defaultdict(list)
        for card in cards:
            # max() also supports logs created before "shown" events were added.
            exposures = max(
                shown_counts[card.id],
                answer_counts[card.id],
                rating_counts[card.id],
            )
            evidence = answer_scores[card.id] + rating_scores[card.id]
            mastery = sum(evidence) / len(evidence) if evidence else 1.0
            priorities[(exposures, mastery)].append(card)

        shuffle = randomizer or SystemRandom()
        ordered: list[Card] = []
        for priority in sorted(priorities):
            tied_cards = priorities[priority]
            shuffle.shuffle(tied_cards)
            ordered.extend(tied_cards)
        return ordered

    def saved_card_ids(self) -> set[str]:
        saved: set[str] = set()
        for event in self.events():
            if event["type"] == "saved":
                if not isinstance(event["value"], bool):
                    raise ValueError("Saved-card events must contain a boolean value.")
                if event["value"]:
                    saved.add(event["card_id"])
                else:
                    saved.discard(event["card_id"])
        return saved

    def reviewed_card_ids(self) -> set[str]:
        return {event["card_id"] for event in self.events() if event["type"] == "rating"}

    def set_state(self, card_id: str, state: str) -> None:
        if state not in STUDY_STATES:
            raise ValueError(f"State must be one of: {', '.join(sorted(STUDY_STATES))}.")
        self.append(card_id, "state", state)

    def states(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for event in self.events():
            if event["type"] == "state":
                state = event["value"]
                if not isinstance(state, str) or state not in STUDY_STATES:
                    raise ValueError(f"Invalid study state for card '{event['card_id']}'.")
                result[event["card_id"]] = state
        return result

    def set_note(self, card_id: str, note: str) -> None:
        self.append(card_id, "note", note)

    def notes(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for event in self.events():
            if event["type"] == "note":
                note = event["value"]
                if not isinstance(note, str):
                    raise ValueError(f"Invalid note for card '{event['card_id']}'.")
                result[event["card_id"]] = note
        return result
