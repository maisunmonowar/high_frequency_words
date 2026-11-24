"""Application entry point."""

from __future__ import annotations

import argparse
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Sequence

from .app import StudyApp
from .cards import load_cards
from .custom_cards import CustomCardStore, edit_card_interactively
from .qr_sync import export_qr_frames, import_qr_images
from .scheduler import ReviewScheduler
from .storage import CardStore
from .study_log import StudyLog


def _data_directory() -> Path:
    configured_directory = os.environ.get("BJT_STUDY_DATA_DIR")
    if configured_directory:
        return Path(configured_directory).expanduser()
    return Path.home() / ".bjt-study-app"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Study business Japanese in the terminal.")
    parser.add_argument(
        "--daily-new-limit",
        type=int,
        default=20,
        help="Maximum number of unseen cards to introduce per day (default: 20).",
    )
    parser.add_argument(
        "--exclude-listening",
        action="store_true",
        help="Exclude listening practice from study-mode rotation.",
    )
    commands = parser.add_subparsers(dest="command")
    import_csv = commands.add_parser("import-csv", help="Import custom cards from CSV.")
    import_csv.add_argument("path", type=Path)
    import_json = commands.add_parser("import-json", help="Restore custom cards from JSON.")
    import_json.add_argument("path", type=Path)
    commands.add_parser("drafts", help="List custom cards and fields still needed.")
    edit = commands.add_parser("edit", help="Edit a custom card or complete its draft.")
    edit.add_argument("card_id")
    export_json = commands.add_parser("export-json", help="Export custom cards to JSON.")
    export_json.add_argument("path", type=Path)
    state = commands.add_parser("state", help="Set a card's active, known, or suspended state.")
    state.add_argument("card_id")
    state.add_argument("value", choices=("active", "known", "suspended"))
    note = commands.add_parser("note", help="Read or update a card's personal note.")
    note.add_argument("card_id")
    note.add_argument("text", nargs="?")
    note.add_argument("--clear", action="store_true")
    export_qr = commands.add_parser(
        "export-qr",
        help="Export recent study events as QR image frames.",
    )
    export_qr.add_argument("directory", type=Path)
    export_qr.add_argument(
        "--since",
        help="Export events since an ISO-8601 timestamp (defaults to the last 30 days).",
    )
    import_qr = commands.add_parser(
        "import-qr",
        help="Import study events from one or more QR image files.",
    )
    import_qr.add_argument("images", nargs="+", type=Path)
    return parser


def _parse_since(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc) - timedelta(days=30)
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("--since must be an ISO-8601 timestamp.") from error
    if timestamp.tzinfo is None:
        raise ValueError("--since must include a timezone.")
    return timestamp.astimezone(timezone.utc)


def main(argv: Sequence[str] | None = None) -> None:
    args = _build_parser().parse_args(argv)
    data_directory = _data_directory()
    cards = load_cards(Path(__file__).parent / "data" / "cards.json")
    card_store = CardStore(data_directory / "cards.sqlite3")
    card_store.seed(cards)
    custom_store = CustomCardStore(data_directory / "cards.sqlite3")
    reserved_ids = {card.id for card in card_store.all()}
    custom_ids = {card.id for card in custom_store.all()}

    if args.command == "import-csv":
        count = custom_store.import_csv(args.path, reserved_ids)
        print(f"Imported {count} new custom card(s).")
        return
    if args.command == "import-json":
        count = custom_store.import_json(args.path, reserved_ids)
        print(f"Restored {count} custom card(s).")
        return
    if args.command == "drafts":
        drafts = custom_store.all()
        if not drafts:
            print("No custom cards found.")
            return
        for draft in drafts:
            status = "ready" if draft.is_ready_to_study else "draft"
            print(f"{draft.id}\t{draft.term}\t{status}")
            if not draft.is_ready_to_study:
                print(f"\tMissing: {', '.join(draft.validation_errors())}")
        return
    if args.command == "edit":
        edit_card_interactively(custom_store, args.card_id)
        return
    if args.command == "export-json":
        custom_store.export_json(args.path)
        print(f"Exported {len(custom_store.all())} custom card(s) to {args.path}.")
        return
    if args.command == "export-qr":
        study_log = StudyLog(data_directory / "events.jsonl")
        since = _parse_since(args.since)
        recent_events = []
        for event in study_log.events():
            try:
                timestamp = datetime.fromisoformat(
                    event["timestamp"].replace("Z", "+00:00")
                )
            except ValueError as error:
                raise ValueError(
                    f"Invalid timestamp for study event '{event['event_id']}'."
                ) from error
            if timestamp.tzinfo is None:
                raise ValueError(
                    f"Study event '{event['event_id']}' has no timezone."
                )
            if timestamp.astimezone(timezone.utc) >= since:
                recent_events.append(event)
        image_paths = export_qr_frames(recent_events, args.directory)
        print(
            f"Exported {len(recent_events)} study event(s) as "
            f"{len(image_paths)} QR frame(s) to {args.directory}."
        )
        return
    if args.command == "import-qr":
        study_log = StudyLog(data_directory / "events.jsonl")
        results = import_qr_images(
            args.images,
            data_directory / "qr-inbox",
            study_log,
        )
        for result in results:
            if result.missing_frames:
                print(
                    f"Batch {result.batch_id}: received {result.received_frames}/"
                    f"{result.total_frames} frames; {len(result.missing_frames)} "
                    "missing. Add the remaining images and retry."
                )
            else:
                print(
                    f"Batch {result.batch_id}: imported "
                    f"{result.imported_events} new event(s)."
                )
        return
    if args.command in ("state", "note"):
        if args.card_id not in reserved_ids | custom_ids:
            raise KeyError(f"Card '{args.card_id}' does not exist.")
        study_log = StudyLog(data_directory / "events.jsonl")
        if args.command == "state":
            study_log.set_state(args.card_id, args.value)
            print(f"Card '{args.card_id}' is now {args.value}.")
            return
        if args.clear and args.text is not None:
            raise ValueError("Provide note text or --clear, not both.")
        if args.clear:
            study_log.set_note(args.card_id, "")
            print(f"Cleared note for '{args.card_id}'.")
        elif args.text is not None:
            study_log.set_note(args.card_id, args.text)
            print(f"Saved note for '{args.card_id}'.")
        else:
            print(study_log.notes().get(args.card_id, "No personal note."))
        return

    custom_cards = [draft.to_card() for draft in custom_store.all() if draft.is_ready_to_study]
    all_cards = card_store.all() + custom_cards
    if len({card.id for card in all_cards}) != len(all_cards):
        raise ValueError("A custom card ID conflicts with the curated card deck.")
    study_log = StudyLog(data_directory / "events.jsonl")
    due_cards = ReviewScheduler(
        study_log,
        daily_new_limit=args.daily_new_limit,
    ).due_cards(all_cards)
    StudyApp(
        due_cards,
        study_log,
        exclude_listening=args.exclude_listening,
        reference_cards=all_cards,
    ).run()


if __name__ == "__main__":
    main()
