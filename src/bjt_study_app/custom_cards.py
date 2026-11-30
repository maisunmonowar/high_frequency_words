"""Editable user cards, including incomplete imported drafts."""

from __future__ import annotations

import csv
import json
import sqlite3
from collections.abc import Iterable, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator
from uuid import uuid4

from .cards import Card


_TEXT_FIELDS = (
    "term",
    "reading",
    "meaning",
    "example_sentence",
    "example_translation",
    "domain",
    "level",
)
_ALL_FIELDS = {
    "id",
    *_TEXT_FIELDS,
    "choices",
    "answer_index",
    "reading_confirmed",
    "meaning_confirmed",
}


@dataclass(frozen=True)
class CardDraft:
    id: str
    term: str
    reading: str = ""
    meaning: str = ""
    example_sentence: str = ""
    example_translation: str = ""
    domain: str = ""
    level: str = ""
    choices: tuple[str, ...] = ()
    answer_index: int | None = None
    reading_confirmed: bool = False
    meaning_confirmed: bool = False

    @classmethod
    def from_mapping(cls, data: Mapping[str, object]) -> CardDraft:
        unknown_fields = set(data) - _ALL_FIELDS
        if unknown_fields:
            raise ValueError(f"Unknown card field(s): {', '.join(sorted(unknown_fields))}.")

        values: dict[str, object] = {}
        for field in _TEXT_FIELDS:
            value = data.get(field, "")
            if not isinstance(value, str):
                raise ValueError(f"Card field '{field}' must be text.")
            values[field] = value.strip()
        if not values["term"]:
            raise ValueError("Card field 'term' must be a non-empty string.")

        card_id = data.get("id") or f"custom-{uuid4().hex}"
        if not isinstance(card_id, str) or not card_id.strip():
            raise ValueError("Card field 'id' must be a non-empty string.")

        choices = data.get("choices", ())
        if not isinstance(choices, (list, tuple)) or any(
            not isinstance(choice, str) for choice in choices
        ):
            raise ValueError("Card field 'choices' must be an array of strings.")

        answer_index = data.get("answer_index")
        if answer_index in ("", None):
            answer_index = None
        elif (
            not isinstance(answer_index, int)
            or isinstance(answer_index, bool)
        ):
            raise ValueError("Card field 'answer_index' must be an integer.")

        confirmations: dict[str, bool] = {}
        for field in ("reading_confirmed", "meaning_confirmed"):
            value = data.get(field, False)
            if not isinstance(value, bool):
                raise ValueError(f"Card field '{field}' must be true or false.")
            confirmations[field] = value

        return cls(
            id=card_id.strip(),
            **values,
            choices=tuple(choice.strip() for choice in choices),
            answer_index=answer_index,
            **confirmations,
        )

    @classmethod
    def from_csv_row(cls, row: Mapping[str | None, str | None], row_number: int) -> CardDraft:
        if None in row:
            raise ValueError(f"CSV row {row_number} has more values than its header.")

        values = {key: (value or "").strip() for key, value in row.items() if key is not None}
        choices_text = values.get("choices", "")
        if choices_text:
            try:
                choices = json.loads(choices_text)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"CSV row {row_number} has invalid JSON in the choices column."
                ) from error
        else:
            choices = []

        answer_index_text = values.get("answer_index", "")
        try:
            answer_index: int | None = int(answer_index_text) if answer_index_text else None
        except ValueError as error:
            raise ValueError(
                f"CSV row {row_number} has an invalid answer_index."
            ) from error

        data: dict[str, object] = {
            **values,
            "choices": choices,
            "answer_index": answer_index,
        }
        for field in ("reading_confirmed", "meaning_confirmed"):
            value = values.get(field, "").lower()
            if value not in ("", "true", "false"):
                raise ValueError(f"CSV row {row_number} has an invalid {field} value.")
            data[field] = value == "true"
        try:
            draft = cls.from_mapping(data)
        except ValueError as error:
            raise ValueError(f"CSV row {row_number}: {error}") from error
        if not draft.term:
            raise ValueError(f"CSV row {row_number} must include a term.")
        return draft

    @classmethod
    def from_dict(cls, data: object) -> CardDraft:
        if not isinstance(data, dict):
            raise ValueError("Each custom card must be a JSON object.")
        return cls.from_mapping(data)

    def to_dict(self) -> dict[str, object]:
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
            "reading_confirmed": self.reading_confirmed,
            "meaning_confirmed": self.meaning_confirmed,
        }

    def validation_errors(self) -> list[str]:
        errors = [field for field in _TEXT_FIELDS if not getattr(self, field).strip()]
        if len(self.choices) < 2 or any(not choice.strip() for choice in self.choices):
            errors.append("choices (at least two)")
        choice_keys = [choice.strip().casefold() for choice in self.choices]
        if len(choice_keys) != len(set(choice_keys)):
            errors.append("choices (duplicate entries are ambiguous)")
        if self.answer_index is None or not 0 <= self.answer_index < len(self.choices):
            errors.append("answer_index")
        elif self.choices[self.answer_index] != self.meaning:
            errors.append("answer_index (must point to the meaning)")
        if self.reading and not self.reading_confirmed:
            errors.append("reading confirmation")
        if self.meaning and not self.meaning_confirmed:
            errors.append("meaning confirmation")
        return errors

    @property
    def is_ready_to_study(self) -> bool:
        return not self.validation_errors()

    def to_card(self) -> Card:
        errors = self.validation_errors()
        if errors:
            raise ValueError(f"Card '{self.id}' is incomplete: {', '.join(errors)}.")
        return Card.from_dict(
            {
                **self.to_dict(),
                "choices": list(self.choices),
            }
        )


class CustomCardStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS custom_cards (
                    id TEXT PRIMARY KEY,
                    term TEXT NOT NULL,
                    reading TEXT NOT NULL,
                    meaning TEXT NOT NULL,
                    card_json TEXT NOT NULL,
                    UNIQUE(term, reading, meaning)
                )
                """
            )

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def add_many(
        self,
        cards: Iterable[CardDraft],
        reserved_ids: set[str] | None = None,
        reserved_terms: set[str] | None = None,
    ) -> int:
        reserved_ids = reserved_ids or set()
        normalized_reserved_terms = {
            term.strip().casefold()
            for term in (reserved_terms or set())
        }
        inserted = 0
        with self._connection() as connection:
            for card in cards:
                if card.id in reserved_ids:
                    raise ValueError(f"Card ID '{card.id}' belongs to the curated deck.")
                if card.term.strip().casefold() in normalized_reserved_terms:
                    raise ValueError(
                        f"Term '{card.term}' already belongs to the curated deck."
                    )

                existing = connection.execute(
                    """
                    SELECT id, card_json FROM custom_cards
                    WHERE id = ? OR (term = ? AND reading = ? AND meaning = ?)
                    """,
                    (card.id, card.term, card.reading, card.meaning),
                ).fetchone()
                if existing is not None:
                    existing_data = json.loads(existing[1])
                    candidate_data = card.to_dict()
                    existing_data.pop("id", None)
                    candidate_data.pop("id", None)
                    if existing_data == candidate_data:
                        continue
                    raise ValueError(
                        f"Imported card '{card.term}' conflicts with existing card "
                        f"'{existing[0]}'; edit the existing card instead."
                    )

                connection.execute(
                    """
                    INSERT INTO custom_cards (id, term, reading, meaning, card_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        card.id,
                        card.term,
                        card.reading,
                        card.meaning,
                        json.dumps(card.to_dict(), ensure_ascii=False),
                    ),
                )
                inserted += 1
        return inserted

    def import_csv(
        self,
        path: str | Path,
        reserved_ids: set[str] | None = None,
        reserved_terms: set[str] | None = None,
    ) -> int:
        with Path(path).open(encoding="utf-8-sig", newline="") as card_file:
            reader = csv.DictReader(card_file)
            headers = reader.fieldnames
            if not headers or "term" not in headers:
                raise ValueError("CSV file must have a header row containing 'term'.")
            if len(headers) != len(set(headers)):
                raise ValueError("CSV header names must be unique.")
            unknown = set(headers) - _ALL_FIELDS
            if unknown:
                raise ValueError(f"Unknown CSV column(s): {', '.join(sorted(unknown))}.")

            drafts = []
            for row_number, row in enumerate(reader, start=2):
                if not row or all(not value for value in row.values() if value is not None):
                    continue
                drafts.append(CardDraft.from_csv_row(row, row_number))
        return self.add_many(drafts, reserved_ids, reserved_terms)

    def import_json(
        self,
        path: str | Path,
        reserved_ids: set[str] | None = None,
        reserved_terms: set[str] | None = None,
    ) -> int:
        with Path(path).open(encoding="utf-8") as card_file:
            data = json.load(card_file)
        if not isinstance(data, list):
            raise ValueError("Custom-card JSON must contain an array.")
        return self.add_many(
            (CardDraft.from_dict(item) for item in data),
            reserved_ids,
            reserved_terms,
        )

    def export_json(self, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        payload = [card.to_dict() for card in self.all()]
        with destination.open("w", encoding="utf-8") as output_file:
            json.dump(payload, output_file, ensure_ascii=False, indent=2)
            output_file.write("\n")

    def get(self, card_id: str) -> CardDraft | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT card_json FROM custom_cards WHERE id = ?", (card_id,)
            ).fetchone()
        return CardDraft.from_dict(json.loads(row[0])) if row is not None else None

    def all(self) -> list[CardDraft]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT card_json FROM custom_cards ORDER BY term, id"
            ).fetchall()
        return [CardDraft.from_dict(json.loads(row[0])) for row in rows]

    def save(self, card: CardDraft) -> None:
        with self._connection() as connection:
            duplicate = connection.execute(
                """
                SELECT id FROM custom_cards
                WHERE term = ? AND reading = ? AND meaning = ? AND id != ?
                """,
                (card.term, card.reading, card.meaning, card.id),
            ).fetchone()
            if duplicate is not None:
                raise ValueError(
                    f"Another custom card already uses this term, reading, and meaning "
                    f"('{duplicate[0]}')."
                )

            result = connection.execute(
                """
                UPDATE custom_cards
                SET term = ?, reading = ?, meaning = ?, card_json = ?
                WHERE id = ?
                """,
                (
                    card.term,
                    card.reading,
                    card.meaning,
                    json.dumps(card.to_dict(), ensure_ascii=False),
                    card.id,
                ),
            )
            if result.rowcount == 0:
                raise KeyError(f"Custom card '{card.id}' does not exist.")


def edit_card_interactively(
    store: CustomCardStore,
    card_id: str,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> CardDraft:
    card = store.get(card_id)
    if card is None:
        raise KeyError(f"Custom card '{card_id}' does not exist.")

    values = {field: getattr(card, field) for field in _TEXT_FIELDS}
    for field in _TEXT_FIELDS:
        label = field.replace("_", " ").capitalize()
        current = values[field]
        entered = input_fn(f"{label} [{current}]: ").strip()
        if entered:
            values[field] = entered

    choices = card.choices
    choices_entry = input_fn(
        f"Choices separated by | [{' | '.join(choices)}]: "
    ).strip()
    if choices_entry:
        choices = tuple(choice.strip() for choice in choices_entry.split("|") if choice.strip())

    answer_index = card.answer_index
    current_answer = str(answer_index + 1) if answer_index is not None else ""
    answer_entry = input_fn(f"Correct choice number [{current_answer}]: ").strip()
    if answer_entry:
        try:
            answer_index = int(answer_entry) - 1
        except ValueError as error:
            raise ValueError("Correct choice must be a positive number.") from error
        if answer_index < 0:
            raise ValueError("Correct choice must be a positive number.")

    reading_confirmed = card.reading_confirmed
    if values["reading"] != card.reading:
        reading_confirmed = False
    if values["reading"]:
        response = input_fn(
            f"Confirm reading '{values['reading']}'? "
            f"[{'Y/n' if reading_confirmed else 'y/N'}]: "
        ).strip().lower()
        if response:
            if response not in ("y", "yes", "n", "no"):
                raise ValueError("Confirm the reading with y or n.")
            reading_confirmed = response in ("y", "yes")

    meaning_confirmed = card.meaning_confirmed
    if values["meaning"] != card.meaning:
        meaning_confirmed = False
    if values["meaning"]:
        response = input_fn(
            f"Confirm meaning '{values['meaning']}'? "
            f"[{'Y/n' if meaning_confirmed else 'y/N'}]: "
        ).strip().lower()
        if response:
            if response not in ("y", "yes", "n", "no"):
                raise ValueError("Confirm the meaning with y or n.")
            meaning_confirmed = response in ("y", "yes")

    updated = CardDraft(
        id=card.id,
        **values,
        choices=choices,
        answer_index=answer_index,
        reading_confirmed=reading_confirmed,
        meaning_confirmed=meaning_confirmed,
    )
    store.save(updated)
    if updated.is_ready_to_study:
        output_fn(f"Saved '{updated.term}'. It is ready to study.")
    else:
        output_fn(
            f"Saved '{updated.term}' as a draft. Still needed: "
            f"{', '.join(updated.validation_errors())}."
        )
    return updated
