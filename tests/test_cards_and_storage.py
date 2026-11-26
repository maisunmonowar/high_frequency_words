import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from bjt_study_app import Card, CardStore, load_cards


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CARDS = PROJECT_ROOT / "src" / "bjt_study_app" / "data" / "cards.json"


class CardTests(unittest.TestCase):
    def test_loads_500_unique_valid_cards(self):
        cards = load_cards(SAMPLE_CARDS)

        self.assertEqual(len(cards), 500)
        self.assertEqual(len({card.id for card in cards}), 500)
        self.assertTrue(all(card.choices[card.answer_index] == card.meaning for card in cards))
        tier_counts = {
            tier: sum(card.tier == tier for card in cards)
            for tier in ("essential", "domain", "sentence_pattern")
        }
        self.assertEqual(tier_counts, {
            "essential": 300,
            "domain": 150,
            "sentence_pattern": 50,
        })

    def test_rejects_duplicate_ids(self):
        card = load_cards(SAMPLE_CARDS)[0].to_dict()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cards.json"
            path.write_text(json.dumps([card, card]), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "unique"):
                load_cards(path)

    def test_rejects_answer_outside_choices(self):
        card = load_cards(SAMPLE_CARDS)[0].to_dict()
        card["answer_index"] = len(card["choices"])

        with self.assertRaisesRegex(ValueError, "answer_index"):
            Card.from_dict(card)

    def test_rejects_choice_that_does_not_match_meaning(self):
        card = load_cards(SAMPLE_CARDS)[0].to_dict()
        card["choices"][card["answer_index"]] = "not the meaning"

        with self.assertRaisesRegex(ValueError, "match"):
            Card.from_dict(card)


class CardStoreTests(unittest.TestCase):
    def test_seed_is_idempotent_and_cards_survive_reopen(self):
        cards = load_cards(SAMPLE_CARDS)
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "study.sqlite3"
            store = CardStore(database)

            self.assertEqual(store.seed(cards), 500)
            self.assertEqual(store.seed(cards), 0)
            self.assertEqual(CardStore(database).all(), sorted(cards, key=lambda card: card.id))

    def test_seed_rejects_changed_content_for_existing_id(self):
        card = load_cards(SAMPLE_CARDS)[0]
        changed = Card(
            **{**card.__dict__, "meaning": "changed meaning"}
        )
        with tempfile.TemporaryDirectory() as directory:
            store = CardStore(Path(directory) / "study.sqlite3")
            store.seed([card])

            with self.assertRaisesRegex(ValueError, "immutable"):
                store.seed([changed])

    def test_sqlite_rejects_card_updates(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "study.sqlite3"
            store = CardStore(database)
            store.seed([card])

            with closing(sqlite3.connect(database)) as connection:
                with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
                    connection.execute(
                        "UPDATE cards SET meaning = ? WHERE id = ?",
                        ("changed meaning", card.id),
                    )


if __name__ == "__main__":
    unittest.main()
