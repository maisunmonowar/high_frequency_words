import random
import string
import tempfile
import unittest
from pathlib import Path

import qrcode
import zxingcpp
from PIL import Image

from bjt_study_app.qr_sync import export_qr_frames, import_qr_images
from bjt_study_app.study_log import StudyLog


class QRSyncTests(unittest.TestCase):
    def test_partial_frames_resume_and_import_events_exactly_once(self):
        randomizer = random.Random(17)
        alphabet = string.ascii_letters + string.digits
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_log = StudyLog(root / "source.jsonl")
            for index in range(15):
                value = "".join(randomizer.choices(alphabet, k=240))
                source_log.append(f"word-{index}", "note", value)

            images = export_qr_frames(source_log.events(), root / "export")
            self.assertGreater(len(images), 1)

            destination_log = StudyLog(root / "destination.jsonl")
            inbox = root / "inbox"
            partial = import_qr_images([images[0]], inbox, destination_log)
            self.assertEqual(partial[0].received_frames, 1)
            self.assertGreater(len(partial[0].missing_frames), 0)
            self.assertEqual(destination_log.events(), [])

            complete = import_qr_images(images[1:], inbox, destination_log)
            self.assertEqual(complete[0].missing_frames, ())
            self.assertEqual(complete[0].imported_events, 15)
            self.assertEqual(
                [event["event_id"] for event in destination_log.events()],
                [event["event_id"] for event in source_log.events()],
            )

            duplicate = import_qr_images(images, inbox, destination_log)
            self.assertEqual(duplicate[0].imported_events, 0)
            self.assertEqual(len(destination_log.events()), 15)

    def test_invalid_packet_is_rejected_and_discarded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_log = StudyLog(root / "source.jsonl")
            source_log.append("word-1", "rating", "good")
            exported = export_qr_frames(source_log.events(), root / "export")[0]
            with Image.open(exported) as image:
                payload = zxingcpp.read_barcodes(
                    image,
                    formats=zxingcpp.BarcodeFormat.QRCode,
                )[0].text

            parts = payload.split("|")
            parts[-1] = ("A" if parts[-1][0] != "A" else "B") + parts[-1][1:]
            code = qrcode.QRCode()
            code.add_data("|".join(parts))
            code.make(fit=True)
            corrupted_image = root / "corrupted.png"
            code.make_image().save(corrupted_image)

            destination_log = StudyLog(root / "destination.jsonl")
            inbox = root / "inbox"
            with self.assertRaises(ValueError):
                import_qr_images([corrupted_image], inbox, destination_log)
            self.assertEqual(destination_log.events(), [])
            self.assertEqual(list(inbox.iterdir()), [])

    def test_import_rejects_conflicting_event_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            log = StudyLog(Path(directory) / "events.jsonl")
            first = {
                "event_id": "same-id",
                "timestamp": "2025-01-01T00:00:00+00:00",
                "card_id": "word-1",
                "type": "rating",
                "value": "good",
            }
            conflict = {**first, "value": "again"}

            self.assertEqual(log.import_events([first]), 1)
            with self.assertRaisesRegex(ValueError, "Conflicting study events"):
                log.import_events([conflict])
            self.assertEqual(log.events(), [first])


if __name__ == "__main__":
    unittest.main()
