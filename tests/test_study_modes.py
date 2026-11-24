import unittest
from collections import Counter
from pathlib import Path
from random import Random

from bjt_study_app import load_cards
from bjt_study_app.study_modes import STUDY_MODES, assign_modes, romanize_reading


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CARDS = PROJECT_ROOT / "src" / "bjt_study_app" / "data" / "cards.json"


class StudyModeTests(unittest.TestCase):
    def test_rotation_uses_each_mode_before_repeating(self):
        cards = load_cards(SAMPLE_CARDS)[:7]

        modes = assign_modes(cards, randomizer=Random(7))
        counts = Counter(modes.values())

        self.assertEqual(set(counts), set(STUDY_MODES))
        self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)

    def test_listening_can_be_excluded_from_rotation(self):
        cards = load_cards(SAMPLE_CARDS)

        modes = assign_modes(cards, exclude_listening=True, randomizer=Random(7))

        self.assertNotIn("listening", modes.values())

    def test_romanizes_kana_reading(self):
        self.assertEqual(romanize_reading("かくにん"), "kakunin")

    def test_rejects_empty_or_unknown_mode_rotation(self):
        card = load_cards(SAMPLE_CARDS)[0]
        with self.assertRaisesRegex(ValueError, "At least one"):
            assign_modes([card], modes=())
        with self.assertRaisesRegex(ValueError, "Unknown study mode"):
            assign_modes([card], modes=("unknown",))


if __name__ == "__main__":
    unittest.main()
