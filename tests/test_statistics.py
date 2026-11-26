import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bjt_study_app import load_cards
from bjt_study_app.statistics import StudyStatistics
from bjt_study_app.settings import DailyGoals, GoalSettings
from bjt_study_app.study_log import StudyLog


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CARDS = PROJECT_ROOT / "src" / "bjt_study_app" / "data" / "cards.json"


class StudyStatisticsTests(unittest.TestCase):
    def test_goal_settings_persist_and_validate(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = GoalSettings(Path(directory) / "goals.json")
            self.assertEqual(settings.load(), DailyGoals())

            settings.save(DailyGoals(reviews=25, minutes=40))
            self.assertEqual(settings.load(), DailyGoals(reviews=25, minutes=40))

            with self.assertRaisesRegex(ValueError, "non-negative"):
                settings.save(DailyGoals(reviews=-1, minutes=30))

    def test_summary_counts_reviews_accuracy_counts_and_streak(self):
        cards = load_cards(SAMPLE_CARDS)[:3]
        now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            log = StudyLog(path)
            import json
            yesterday = now - timedelta(days=1)
            with path.open("w", encoding="utf-8") as event_file:
                event_id = 0
                for card_id, event_type, value, timestamp in (
                    (cards[0].id, "shown", True, yesterday),
                    (cards[0].id, "answer", cards[0].answer_index, yesterday),
                    (cards[0].id, "rating", "good", yesterday),
                    (cards[1].id, "answer", (cards[1].answer_index + 1) % len(cards[1].choices), now),
                    (cards[1].id, "rating", "again", now),
                ):
                    event_id += 1
                    event_file.write(json.dumps({
                        "event_id": f"test-{event_id}",
                        "timestamp": timestamp.isoformat(),
                        "card_id": card_id,
                        "type": event_type,
                        "value": value,
                    }) + "\n")
            log.set_note(cards[0].id, "review")
            log.append(cards[0].id, "saved", True)

            summary = StudyStatistics(log).summary(cards, now)

            self.assertEqual(summary.daily_reviews, 1)
            self.assertEqual(summary.weekly_reviews, 2)
            self.assertEqual(summary.answer_accuracy, 0.5)
            self.assertEqual(summary.study_streak, 2)
            self.assertEqual(summary.saved_count, 1)
            self.assertEqual(summary.new_count, 1)
            self.assertEqual(summary.struggling_count, 2)

    def test_card_progress_and_difficult_and_aced_lists(self):
        cards = load_cards(SAMPLE_CARDS)[:3]
        now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(cards[0].id, "answer", cards[0].answer_index)
            log.append(cards[0].id, "rating", "easy")
            log.append(cards[1].id, "answer", (cards[1].answer_index + 1) % len(cards[1].choices))
            log.append(cards[1].id, "rating", "again")
            log.set_note(cards[2].id, "Later")

            statistics = StudyStatistics(log)
            progress = statistics.card_progress(cards, now=now)
            by_id = {item.card.id: item for item in progress}

            self.assertEqual(by_id[cards[0].id].review_count, 1)
            self.assertEqual(by_id[cards[0].id].recent_accuracy, 1.0)
            self.assertEqual(by_id[cards[0].id].rating_history, ("easy",))
            self.assertIsNotNone(by_id[cards[0].id].last_reviewed_at)
            self.assertEqual(by_id[cards[1].id].recent_accuracy, 0.0)
            self.assertEqual(by_id[cards[2].id].state, "new")

            difficult_ids = {item.card.id for item in statistics.difficult_cards(cards)}
            aced_ids = {item.card.id for item in statistics.aced_cards(cards)}
            self.assertIn(cards[1].id, difficult_ids)
            self.assertIn(cards[0].id, aced_ids)

    def test_card_progress_can_sort_and_filter_by_state(self):
        cards = load_cards(SAMPLE_CARDS)[:3]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(cards[0].id, "rating", "good")
            log.append(cards[1].id, "rating", "again")
            log.set_state(cards[0].id, "known")

            progress = StudyStatistics(log).card_progress(
                cards,
                sort_by="reviews",
                state_filter="learning",
            )

            self.assertEqual([item.card.id for item in progress], [cards[1].id])

    def test_summary_reports_daily_goal_progress(self):
        cards = load_cards(SAMPLE_CARDS)[:2]
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            log.append(cards[0].id, "rating", "good")

            summary = StudyStatistics(
                log,
                DailyGoals(reviews=2, minutes=30),
            ).summary(cards)

            self.assertEqual(summary.daily_review_goal, 2)
            self.assertEqual(summary.daily_review_progress, 0.5)
            self.assertEqual(summary.daily_minutes_goal, 30)


if __name__ == "__main__":
    unittest.main()
