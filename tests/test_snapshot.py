import tempfile
import unittest
from pathlib import Path

from bjt_study_app.custom_cards import CardDraft, CustomCardStore
from bjt_study_app.device import DeviceIdentity
from bjt_study_app.snapshot import export_snapshot, restore_snapshot
from bjt_study_app.study_log import StudyLog


class SnapshotAndDeviceTests(unittest.TestCase):
    def test_device_identity_is_stable(self):
        with tempfile.TemporaryDirectory() as directory:
            identity = DeviceIdentity(Path(directory) / "device.json")
            first = identity.id()
            second = identity.id()
            self.assertEqual(first, second)

    def test_lamport_events_are_ordered_and_incremented(self):
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(
                Path(directory) / "events.jsonl",
                device_id="device-a",
            )
            log.append("word-1", "rating", "good")
            log.append("word-2", "rating", "again")

            events = log.ordered_events()
            self.assertEqual([event["lamport"] for event in events], [1, 2])
            self.assertEqual(log.lamport_clock(), 2)

    def test_snapshot_restore_merges_events_and_custom_cards_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_log = StudyLog(root / "source-events.jsonl", "device-a")
            source_log.append("word-1", "rating", "good")
            source_cards = CustomCardStore(root / "source.sqlite3")
            source_cards.add_many([
                CardDraft(
                    id="custom-1",
                    term="見積",
                    reading="みつもり",
                    meaning="estimate",
                    reading_confirmed=True,
                    meaning_confirmed=True,
                )
            ])

            snapshot_path = root / "backup.json"
            export_snapshot(snapshot_path, source_log, source_cards, "device-a")

            destination_log = StudyLog(root / "destination-events.jsonl", "device-b")
            destination_cards = CustomCardStore(root / "destination.sqlite3")
            restored_events, restored_cards = restore_snapshot(
                snapshot_path,
                destination_log,
                destination_cards,
            )
            repeated_events, repeated_cards = restore_snapshot(
                snapshot_path,
                destination_log,
                destination_cards,
            )

            self.assertEqual(restored_events, 1)
            self.assertEqual(restored_cards, 1)
            self.assertEqual(repeated_events, 0)
            self.assertEqual(repeated_cards, 0)
            self.assertEqual(destination_log.lamport_clock(), 1)

    def test_snapshot_restore_rejects_curated_term_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot_path = root / "backup.json"
            study_log = StudyLog(root / "source-events.jsonl", "device-a")
            custom_cards = CustomCardStore(root / "source.sqlite3")
            custom_cards.add_many([
                CardDraft(
                    id="custom-curated",
                    term="承認",
                    reading="しょうにん",
                    meaning="approval",
                    reading_confirmed=True,
                    meaning_confirmed=True,
                )
            ])
            export_snapshot(snapshot_path, study_log, custom_cards, "device-a")

            destination_log = StudyLog(root / "destination-events.jsonl", "device-b")
            destination_cards = CustomCardStore(root / "destination.sqlite3")

            with self.assertRaisesRegex(ValueError, "curated deck"):
                restore_snapshot(
                    snapshot_path,
                    destination_log,
                    destination_cards,
                    reserved_terms={"承認"},
                )


if __name__ == "__main__":
    unittest.main()
