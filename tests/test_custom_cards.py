import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bjt_study_app import CardDraft, CustomCardStore
from bjt_study_app.__main__ import main
from bjt_study_app.custom_cards import edit_card_interactively
from bjt_study_app.study_log import StudyLog


class CustomCardStoreTests(unittest.TestCase):
    def test_validation_reports_ambiguous_duplicate_choices(self):
        draft = CardDraft.from_mapping(
            {
                "term": "確認",
                "choices": ["check", "Check"],
                "answer_index": 0,
            }
        )

        self.assertIn(
            "choices (duplicate entries are ambiguous)",
            draft.validation_errors(),
        )

    def test_imports_incomplete_csv_as_persistent_idempotent_draft(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "words.csv"
            csv_path.write_text(
                "term,reading,meaning\n承認,,\n",
                encoding="utf-8",
            )
            store = CustomCardStore(root / "cards.sqlite3")

            self.assertEqual(store.import_csv(csv_path), 1)
            draft = store.all()[0]
            self.assertEqual(draft.term, "承認")
            self.assertFalse(draft.is_ready_to_study)
            self.assertIn("reading", draft.validation_errors())
            self.assertEqual(store.import_csv(csv_path), 0)
            self.assertEqual(store.get(draft.id), draft)

    def test_editor_can_complete_and_confirm_an_imported_draft(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "words.csv"
            csv_path.write_text("term\n承認\n", encoding="utf-8")
            store = CustomCardStore(root / "cards.sqlite3")
            store.import_csv(csv_path)
            draft = store.all()[0]
            answers = iter(
                [
                    "",
                    "しょうにん",
                    "approval",
                    "承認をお願いします。",
                    "Please approve it.",
                    "office procedures",
                    "N4",
                    "approval|rejection",
                    "1",
                    "y",
                    "y",
                ]
            )
            messages: list[str] = []

            updated = edit_card_interactively(
                store,
                draft.id,
                input_fn=lambda _prompt: next(answers),
                output_fn=messages.append,
            )

            self.assertTrue(updated.is_ready_to_study)
            self.assertEqual(updated.to_card().reading, "しょうにん")
            self.assertTrue(updated.reading_confirmed)
            self.assertTrue(updated.meaning_confirmed)
            self.assertIn("ready to study", messages[-1])

    def test_json_export_and_restore_preserves_incomplete_drafts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "words.csv"
            csv_path.write_text("term,reading\n承認,しょうにん\n", encoding="utf-8")
            original = CustomCardStore(root / "original.sqlite3")
            original.import_csv(csv_path)
            expected = original.all()

            export_path = root / "custom-cards.json"
            original.export_json(export_path)
            restored = CustomCardStore(root / "restored.sqlite3")

            self.assertEqual(restored.import_json(export_path), 1)
            self.assertEqual(restored.all(), expected)

    def test_csv_import_rejects_curated_card_id_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "words.csv"
            csv_path.write_text("id,term\nbusiness-001,承認\n", encoding="utf-8")
            store = CustomCardStore(root / "cards.sqlite3")

            with self.assertRaisesRegex(ValueError, "curated deck"):
                store.import_csv(csv_path, {"business-001"})

    def test_csv_import_rejects_curated_term_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "words.csv"
            csv_path.write_text("term\n承認\n", encoding="utf-8")
            store = CustomCardStore(root / "cards.sqlite3")

            with self.assertRaisesRegex(ValueError, "curated deck"):
                store.import_csv(csv_path, reserved_terms={"承認"})

    def test_json_import_rejects_curated_term_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            json_path = root / "cards.json"
            json_path.write_text(
                '[{"term": "承認", "reading": "", "meaning": ""}]',
                encoding="utf-8",
            )
            store = CustomCardStore(root / "cards.sqlite3")

            with self.assertRaisesRegex(ValueError, "curated deck"):
                store.import_json(json_path, reserved_terms={"承認"})

    def test_cli_imports_and_exports_custom_cards(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "words.csv"
            csv_path.write_text("term\n承認\n", encoding="utf-8")
            export_path = root / "custom-cards.json"

            with patch("bjt_study_app.__main__._data_directory", return_value=root):
                main(["import-csv", str(csv_path)])
                main(["export-json", str(export_path)])

            restored_store = CustomCardStore(root / "cards.sqlite3")
            self.assertEqual(len(restored_store.all()), 1)
            self.assertTrue(export_path.exists())

    def test_cli_updates_personal_notes_and_card_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("bjt_study_app.__main__._data_directory", return_value=root):
                main(["note", "business-001", "Use in formal requests."])
                main(["state", "business-001", "suspended"])

            log = StudyLog(root / "events.jsonl")
            self.assertEqual(log.notes()["business-001"], "Use in formal requests.")
            self.assertEqual(log.states()["business-001"], "suspended")


if __name__ == "__main__":
    unittest.main()
