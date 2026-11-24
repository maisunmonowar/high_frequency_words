import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bjt_study_app import load_cards
from bjt_study_app.scheduler import ReviewScheduler
from bjt_study_app.study_log import StudyLog


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CARDS = PROJECT_ROOT / "src" / "bjt_study_app" / "data" / "cards.json"


class ReviewSchedulerTests(unittest.TestCase):
    def test_new_good_and_review_states_follow_sm2_intervals(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            scheduler = ReviewScheduler(log)

            new_state = scheduler.states([card])[card.id]
            self.assertEqual(new_state.phase, "new")
            self.assertIsNone(new_state.due_at)

            log.append(card.id, "rating", "good")
            learning_state = scheduler.states([card])[card.id]
            self.assertEqual(learning_state.phase, "learning")
            self.assertEqual(learning_state.interval, timedelta(days=1))
            self.assertEqual(learning_state.ease_factor, 2.5)

            log.append(card.id, "rating", "easy")
            review_state = scheduler.states([card])[card.id]
            self.assertEqual(review_state.phase, "review")
            self.assertEqual(review_state.interval, timedelta(days=6))
            self.assertEqual(review_state.ease_factor, 2.6)

    def test_again_returns_card_to_learning_for_a_short_retry(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(card.id, "rating", "again")

            state = ReviewScheduler(log).states([card])[card.id]

            self.assertEqual(state.phase, "learning")
            self.assertEqual(state.interval, timedelta(minutes=10))
            self.assertGreater(state.ease_factor, 1.3)

    def test_hard_and_easy_adjust_ease_factor_differently(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(card.id, "rating", "hard")
            hard_ease = ReviewScheduler(log).states([card])[card.id].ease_factor
            log.append(card.id, "rating", "easy")
            easy_ease = ReviewScheduler(log).states([card])[card.id].ease_factor

            self.assertLess(hard_ease, 2.5)
            self.assertGreater(easy_ease, hard_ease)

    def test_due_selection_respects_daily_new_limit_and_card_state(self):
        cards = load_cards(SAMPLE_CARDS)[:3]
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            scheduler = ReviewScheduler(log, daily_new_limit=1)

            first_queue = scheduler.due_cards(cards, now)
            self.assertEqual(len(first_queue), 1)

            log.append(cards[0].id, "rating", "good")
            log.set_state(cards[1].id, "suspended")
            second_queue = scheduler.due_cards(cards, now)

            self.assertEqual(second_queue, [])

    def test_due_review_is_selected_and_not_due_review_is_held(self):
        cards = load_cards(SAMPLE_CARDS)[:2]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(cards[0].id, "rating", "good")
            log.append(cards[1].id, "rating", "good")
            now = datetime.now(timezone.utc) + timedelta(days=2)

            due_cards = ReviewScheduler(log, daily_new_limit=0).due_cards(cards, now)

            self.assertEqual({card.id for card in due_cards}, {card.id for card in cards})

    def test_rejects_negative_new_card_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                ReviewScheduler(StudyLog(Path(directory) / "events.jsonl"), -1)


if __name__ == "__main__":
    unittest.main()
