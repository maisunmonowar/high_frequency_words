"""Card data model and JSON loading."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Card:
    id: str
    term: str
    reading: str
    meaning: str
    example_sentence: str
    example_translation: str
    domain: str
    level: str
    choices: tuple[str, ...]
    answer_index: int
    tier: str = "essential"
    rare: bool = False
    confusing_pair_ids: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: Any) -> Card:
        if not isinstance(data, dict):
            raise ValueError("Each card must be a JSON object.")

        text_fields = (
            "id",
            "term",
            "reading",
            "meaning",
            "example_sentence",
            "example_translation",
            "domain",
            "level",
        )
        for field in text_fields:
            if not isinstance(data.get(field), str) or not data[field].strip():
                raise ValueError(f"Card field '{field}' must be a non-empty string.")

        choices = data.get("choices")
        if (
            not isinstance(choices, list)
            or len(choices) < 2
            or any(not isinstance(choice, str) or not choice.strip() for choice in choices)
        ):
            raise ValueError("Card field 'choices' must contain at least two non-empty strings.")

        answer_index = data.get("answer_index")
        if (
            not isinstance(answer_index, int)
            or isinstance(answer_index, bool)
            or not 0 <= answer_index < len(choices)
        ):
            raise ValueError("Card field 'answer_index' must identify one of the choices.")
        if choices[answer_index] != data["meaning"]:
            raise ValueError("The correct choice must match the card's meaning.")
        tier = data.get("tier", "essential")
        if tier not in {"essential", "domain", "sentence_pattern"}:
            raise ValueError("Card field 'tier' must be essential, domain, or sentence_pattern.")
        rare = data.get("rare", False)
        if type(rare) is not bool:
            raise ValueError("Card field 'rare' must be a boolean.")
        confusing_pair_ids = data.get("confusing_pair_ids", [])
        if (
            not isinstance(confusing_pair_ids, list)
            or any(not isinstance(card_id, str) or not card_id.strip() for card_id in confusing_pair_ids)
        ):
            raise ValueError("Card field 'confusing_pair_ids' must contain card ID strings.")

        return cls(
            id=data["id"],
            term=data["term"],
            reading=data["reading"],
            meaning=data["meaning"],
            example_sentence=data["example_sentence"],
            example_translation=data["example_translation"],
            domain=data["domain"],
            level=data["level"],
            choices=tuple(choices),
            answer_index=answer_index,
            tier=data.get("tier", "essential"),
            rare=rare,
            confusing_pair_ids=tuple(confusing_pair_ids),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "term": self.term,
            "reading": self.reading,
            "meaning": self.meaning,
            "example_sentence": self.example_sentence,
            "example_translation": self.example_translation,
            "domain": self.domain,
            "level": self.level,
            "choices": list(self.choices),
            "answer_index": self.answer_index,
            "tier": self.tier,
            "rare": self.rare,
            "confusing_pair_ids": list(self.confusing_pair_ids),
        }


def load_cards(path: str | Path) -> list[Card]:
    """Load and validate a JSON array of cards."""
    with Path(path).open(encoding="utf-8") as card_file:
        data = json.load(card_file)

    if not isinstance(data, list):
        raise ValueError("The card file must contain a JSON array.")

    cards = [Card.from_dict(item) for item in data]
    ids = [card.id for card in cards]
    if len(ids) != len(set(ids)):
        raise ValueError("Card IDs must be unique.")
    return cards
