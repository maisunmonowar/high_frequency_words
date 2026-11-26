import json
from random import Random
import tempfile
import unittest
from pathlib import Path

from rich.text import Text
from textual.widgets import Static

from bjt_study_app import load_cards
from bjt_study_app.app import StudyApp
from bjt_study_app.study_log import StudyLog
from bjt_study_app.settings import DailyGoals


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CARDS = PROJECT_ROOT / "src" / "bjt_study_app" / "data" / "cards.json"


class StudyAppTests(unittest.IsolatedAsyncioTestCase):
    async def test_answer_rate_and_saved_state_persist(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            app = StudyApp([card], log, mode_rotation=("mcq",))

            async with app.run_test() as pilot:
                await pilot.press(str(card.answer_index + 1))
                self.assertTrue(app.revealed)
                self.assertIn(card.meaning, str(app.query_one("#card", Static).render()))

                await pilot.press("l")
                await pilot.press("g")

            events = log.events()
            self.assertEqual(
                [
                    (event["type"], event["value"])
                    for event in events
                    if event["type"] != "shown"
                ],
                [("answer", card.answer_index), ("saved", True), ("rating", "good")],
            )
            self.assertEqual(log.reviewed_card_ids(), {card.id})
            self.assertEqual(log.saved_card_ids(), {card.id})

    async def test_t_key_speaks_the_current_reading(self):
        card = load_cards(SAMPLE_CARDS)[0]

        class RecordingSpeaker:
            def __init__(self):
                self.spoken = []

            def speak(self, text):
                self.spoken.append(text)

        with tempfile.TemporaryDirectory() as directory:
            speaker = RecordingSpeaker()
            app = StudyApp(
                [card],
                StudyLog(Path(directory) / "events.jsonl"),
                speaker=speaker,
                mode_rotation=("mcq",),
            )

            async with app.run_test() as pilot:
                await pilot.press("t")
                await pilot.pause(0.1)

            self.assertEqual(speaker.spoken, [card.reading])

    async def test_wrong_answer_reveals_correct_choice(self):
        card = load_cards(SAMPLE_CARDS)[0]
        wrong_index = (card.answer_index + 1) % len(card.choices)
        with tempfile.TemporaryDirectory() as directory:
            app = StudyApp(
                [card],
                StudyLog(Path(directory) / "events.jsonl"),
                mode_rotation=("mcq",),
            )

            async with app.run_test() as pilot:
                await pilot.press(str(wrong_index + 1))
                self.assertTrue(app.revealed)
                self.assertIn("Not quite", app.status_message)
                rendered = app.query_one("#card", Static).renderable
                self.assertIsInstance(rendered, Text)
                self.assertIn(card.meaning, rendered.plain)
                wrong_position = rendered.plain.index(card.choices[wrong_index])
                correct_position = rendered.plain.index(card.meaning)
                wrong_style = next(
                    span.style
                    for span in rendered.spans
                    if span.start <= wrong_position < span.end
                )
                correct_style = next(
                    span.style
                    for span in rendered.spans
                    if span.start <= correct_position < span.end
                )
                self.assertEqual(wrong_style, "red bold")
                self.assertEqual(correct_style, "green bold")

    async def test_space_advances_without_recording_a_rating(self):
        cards = load_cards(SAMPLE_CARDS)[:2]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            app = StudyApp(cards, log, mode_rotation=("mcq",))
            first_card = app.cards[0]
            second_card = app.cards[1]
            wrong_index = (first_card.answer_index + 1) % len(first_card.choices)

            async with app.run_test() as pilot:
                await pilot.press(str(wrong_index + 1))
                await pilot.press("space")

                self.assertEqual(app.current_index, 0)
                self.assertEqual(len(app.cards), 1)
                self.assertFalse(app.revealed)
                self.assertIsNone(app.selected_answer_index)
                self.assertEqual(app.reviewed_card_ids, set())

            events = log.events()
            self.assertEqual([event["type"] for event in events], ["shown", "answer", "shown"])
            self.assertEqual(
                [event["card_id"] for event in events],
                [first_card.id, first_card.id, second_card.id],
            )

    async def test_known_state_removes_card_and_persists_across_launches(self):
        cards = load_cards(SAMPLE_CARDS)[:2]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            app = StudyApp(cards, log, mode_rotation=("mcq",))
            known_id = app.cards[0].id
            next_id = app.cards[1].id

            async with app.run_test() as pilot:
                await pilot.press("k")
                self.assertEqual([card.id for card in app.cards], [next_id])
                self.assertEqual(log.states()[known_id], "known")

            resumed = StudyApp(cards, log, mode_rotation=("mcq",))
            self.assertNotIn(known_id, {card.id for card in resumed.cards})

    async def test_skip_only_skips_current_session_and_note_is_shown(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.set_note(card.id, "Review the formal usage.")
            app = StudyApp([card], log, mode_rotation=("mcq",))

            async with app.run_test() as pilot:
                rendered = app.query_one("#card", Static).renderable
                self.assertIn("Review the formal usage.", rendered.plain)
                await pilot.press("x")
                self.assertEqual(app.cards, [])

            self.assertNotIn(card.id, log.states())
            self.assertEqual(log.events()[-1]["type"], "skip")

    async def test_kana_romaji_mode_checks_reading_and_reveals_romaji(self):
        cards = load_cards(SAMPLE_CARDS)
        card = cards[0]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            app = StudyApp(
                [card],
                log,
                mode_rotation=("kana_romaji",),
                reference_cards=cards,
            )
            correct_index = app._correct_answer_index(card)

            async with app.run_test() as pilot:
                await pilot.press(str(correct_index + 1))

                self.assertTrue(app.revealed)
                self.assertIn("Romaji: kakunin", app.query_one("#card", Static).renderable.plain)

            self.assertIs(log.events()[-1]["value"], True)

    async def test_listening_mode_automatically_plays_audio(self):
        card = load_cards(SAMPLE_CARDS)[0]

        class RecordingSpeaker:
            def __init__(self):
                self.spoken = []

            def speak(self, text):
                self.spoken.append(text)

        with tempfile.TemporaryDirectory() as directory:
            speaker = RecordingSpeaker()
            app = StudyApp(
                [card],
                StudyLog(Path(directory) / "events.jsonl"),
                speaker=speaker,
                mode_rotation=("listening",),
            )

            async with app.run_test() as pilot:
                await pilot.pause(0.1)

            self.assertEqual(speaker.spoken, [card.reading])

    async def test_r_key_shows_report_card_and_r_returns_to_study(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            app = StudyApp(
                [card],
                StudyLog(Path(directory) / "events.jsonl"),
                mode_rotation=("mcq",),
                all_cards=[card],
                daily_goals=DailyGoals(reviews=10, minutes=20),
            )

            async with app.run_test() as pilot:
                await pilot.press("r")
                report = app.query_one("#card", Static).renderable
                self.assertIn("Study Report Card", report.plain)
                await pilot.press("r")
                card_view = app.query_one("#card", Static).renderable
                self.assertIn(card.term, card_view.plain)


class StudyOrderTests(unittest.TestCase):
    def test_orders_unseen_then_least_reviewed_then_lower_mastery(self):
        cards = load_cards(SAMPLE_CARDS)[:4]
        unseen, lightly_seen, weak, strong = cards
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(lightly_seen.id, "shown", True)
            for card in (weak, strong):
                log.append(card.id, "shown", True)
                log.append(card.id, "shown", True)
            log.append(weak.id, "answer", (weak.answer_index + 1) % len(weak.choices))
            log.append(weak.id, "rating", "again")
            log.append(strong.id, "answer", strong.answer_index)
            log.append(strong.id, "rating", "easy")

            ordered = log.order_cards(cards, randomizer=Random(5))

            self.assertEqual(ordered, [unseen, lightly_seen, weak, strong])

    def test_randomizes_cards_with_equal_review_history(self):
        cards = load_cards(SAMPLE_CARDS)
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")

            first_order = log.order_cards(cards, randomizer=Random(1))
            second_order = log.order_cards(cards, randomizer=Random(2))

            self.assertNotEqual(first_order, second_order)


class StudyLogTests(unittest.TestCase):
    def test_rejects_malformed_event_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            path.write_text("{bad json}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 1"):
                StudyLog(path).events()


if __name__ == "__main__":
    unittest.main()
