"""Immutable SQLite storage for the curated card bank."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Iterator

from .cards import Card


class CardStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS cards (
                    id TEXT PRIMARY KEY,
                    term TEXT NOT NULL,
                    reading TEXT NOT NULL,
                    meaning TEXT NOT NULL,
                    example_sentence TEXT NOT NULL,
                    example_translation TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    level TEXT NOT NULL,
                    choices_json TEXT NOT NULL,
                    answer_index INTEGER NOT NULL,
                    tier TEXT NOT NULL DEFAULT 'essential',
                    rare INTEGER NOT NULL DEFAULT 0,
                    confusing_pair_ids_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(cards)").fetchall()
            }
            if "tier" not in columns:
                connection.execute(
                    "ALTER TABLE cards ADD COLUMN tier TEXT NOT NULL DEFAULT 'essential'"
                )
            if "rare" not in columns:
                connection.execute(
                    "ALTER TABLE cards ADD COLUMN rare INTEGER NOT NULL DEFAULT 0"
                )
            if "confusing_pair_ids_json" not in columns:
                connection.execute(
                    "ALTER TABLE cards ADD COLUMN confusing_pair_ids_json TEXT NOT NULL DEFAULT '[]'"
                )
            connection.executescript(
                """
                CREATE TRIGGER IF NOT EXISTS cards_are_immutable_update
                BEFORE UPDATE ON cards
                BEGIN
                    SELECT RAISE(ABORT, 'card content is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS cards_are_immutable_delete
                BEFORE DELETE ON cards
                BEGIN
                    SELECT RAISE(ABORT, 'card content is immutable');
                END;
                """
            )

    def seed(self, cards: Iterable[Card]) -> int:
        """Insert unseen cards, rejecting changed content for existing IDs."""
        inserted = 0
        with self._connection() as connection:
            for card in cards:
                values = self._values(card)
                existing = connection.execute(
                    "SELECT * FROM cards WHERE id = ?", (card.id,)
                ).fetchone()
                if existing is not None:
                    if self._row_values(existing) != values:
                        raise ValueError(f"Card '{card.id}' differs from its stored immutable version.")
                    continue

                connection.execute(
                    """
                    INSERT INTO cards (
                        id, term, reading, meaning, example_sentence,
                        example_translation, domain, level, choices_json,
                        answer_index, tier, rare, confusing_pair_ids_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                inserted += 1
        return inserted

    def get(self, card_id: str) -> Card | None:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        return self._to_card(row) if row is not None else None

    def all(self) -> list[Card]:
        with self._connection() as connection:
            rows = connection.execute("SELECT * FROM cards ORDER BY id").fetchall()
        return [self._to_card(row) for row in rows]

    @staticmethod
    def _values(card: Card) -> tuple[object, ...]:
        return (
            card.id,
            card.term,
            card.reading,
            card.meaning,
            card.example_sentence,
            card.example_translation,
            card.domain,
            card.level,
            json.dumps(card.choices, ensure_ascii=False),
            card.answer_index,
            card.tier,
            int(card.rare),
            json.dumps(card.confusing_pair_ids, ensure_ascii=False),
        )

    @staticmethod
    def _row_values(row: sqlite3.Row) -> tuple[object, ...]:
        return (
            row["id"],
            row["term"],
            row["reading"],
            row["meaning"],
            row["example_sentence"],
            row["example_translation"],
            row["domain"],
            row["level"],
            row["choices_json"],
            row["answer_index"],
            row["tier"],
            row["rare"],
            row["confusing_pair_ids_json"],
        )

    @staticmethod
    def _to_card(row: sqlite3.Row) -> Card:
        return Card(
            id=row["id"],
            term=row["term"],
            reading=row["reading"],
            meaning=row["meaning"],
            example_sentence=row["example_sentence"],
            example_translation=row["example_translation"],
            domain=row["domain"],
            level=row["level"],
            choices=tuple(json.loads(row["choices_json"])),
            answer_index=row["answer_index"],
            tier=row["tier"],
            rare=bool(row["rare"]),
            confusing_pair_ids=tuple(json.loads(row["confusing_pair_ids_json"])),
        )
