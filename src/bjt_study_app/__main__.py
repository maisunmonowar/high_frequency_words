"""Application entry point."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Sequence

from .app import StudyApp
from .cards import load_cards
from .custom_cards import CustomCardStore, edit_card_interactively
from .qr_sync import export_qr_frames, import_qr_images
from .scheduler import ReviewScheduler
from .settings import DailyGoals, GoalSettings
from .device import DeviceIdentity
from .snapshot import export_snapshot, restore_snapshot
from .statistics import StudyStatistics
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
    report = commands.add_parser("report", help="Show the report card and study statistics.")
    report.add_argument(
        "--sort",
        choices=("term", "reviews", "accuracy", "last-reviewed", "state"),
        default="term",
    )
    report.add_argument(
        "--filter-state",
        choices=("new", "due", "learning", "review", "known", "suspended"),
    )
    goal = commands.add_parser("goal", help="View or update daily study goals.")
    goal.add_argument("--reviews", type=int)
    goal.add_argument("--minutes", type=int)
    device = commands.add_parser("device", help="Show this device's stable identity.")
    backup = commands.add_parser("backup", help="Export a complete study snapshot.")
    backup.add_argument("path", type=Path)
    restore = commands.add_parser("restore", help="Merge a complete study snapshot.")
    restore.add_argument("path", type=Path)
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
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = _build_parser().parse_args(argv)
    data_directory = _data_directory()
    device_id = DeviceIdentity(data_directory / "device.json").id()
    goal_settings = GoalSettings(data_directory / "goals.json")
    daily_goals = goal_settings.load()
    if args.command == "goal":
        if args.reviews is None and args.minutes is None:
            print(f"Daily review goal: {daily_goals.reviews}")
            print(f"Daily study goal: {daily_goals.minutes} minutes")
            return
        if args.reviews is not None and args.reviews < 0:
            raise ValueError("--reviews must be non-negative.")
        if args.minutes is not None and args.minutes < 0:
            raise ValueError("--minutes must be non-negative.")
        daily_goals = DailyGoals(
            reviews=daily_goals.reviews if args.reviews is None else args.reviews,
            minutes=daily_goals.minutes if args.minutes is None else args.minutes,
        )
        goal_settings.save(daily_goals)
        print(f"Daily review goal: {daily_goals.reviews}")
        print(f"Daily study goal: {daily_goals.minutes} minutes")
        return
    cards = load_cards(Path(__file__).parent / "data" / "cards.json")
    card_store = CardStore(data_directory / "cards.sqlite3")
    card_store.seed(cards)
    custom_store = CustomCardStore(data_directory / "cards.sqlite3")
    reserved_ids = {card.id for card in card_store.all()}
    reserved_terms = {card.term for card in card_store.all()}
    custom_ids = {card.id for card in custom_store.all()}

    if args.command == "device":
        print(device_id)
        return
    if args.command == "backup":
        study_log = StudyLog(data_directory / "events.jsonl", device_id)
        snapshot = export_snapshot(args.path, study_log, custom_store, device_id)
        print(
            f"Backed up {len(snapshot['events'])} event(s) and "
            f"{len(snapshot['custom_cards'])} custom card(s) to {args.path}."
        )
        return
    if args.command == "restore":
        study_log = StudyLog(data_directory / "events.jsonl", device_id)
        imported_events, imported_cards = restore_snapshot(
            args.path,
            study_log,
            custom_store,
            reserved_ids,
            reserved_terms,
        )
        print(
            f"Restored {imported_events} new event(s) and "
            f"{imported_cards} new custom card(s)."
        )
        return

    if args.command == "import-csv":
        count = custom_store.import_csv(args.path, reserved_ids, reserved_terms)
        print(f"Imported {count} new custom card(s).")
        return
    if args.command == "import-json":
        count = custom_store.import_json(args.path, reserved_ids, reserved_terms)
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
        study_log = StudyLog(data_directory / "events.jsonl", device_id)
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
        study_log = StudyLog(data_directory / "events.jsonl", device_id)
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
        study_log = StudyLog(data_directory / "events.jsonl", device_id)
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
    study_log = StudyLog(data_directory / "events.jsonl", device_id)
    if args.command == "report":
        statistics = StudyStatistics(study_log, daily_goals)
        summary = statistics.summary(all_cards)
        accuracy = (
            f"{summary.answer_accuracy:.1%}"
            if summary.answer_accuracy is not None
            else "No answers"
        )
        print("Study Report Card")
        print(f"Today reviews: {summary.daily_reviews}")
        print(
            f"Daily review goal: {summary.daily_reviews}/{summary.daily_review_goal} "
            f"({summary.daily_review_progress:.0%})"
        )
        print(f"Last 7 days reviews: {summary.weekly_reviews}")
        print(f"Answer accuracy: {accuracy}")
        print(f"Study time: {summary.study_minutes} minutes")
        print(
            f"Daily study goal: {summary.study_minutes}/{summary.daily_minutes_goal} minutes "
            f"({summary.daily_minutes_progress:.0%})"
        )
        print(f"Study streak: {summary.study_streak} day(s)")
        print(f"Due: {summary.due_count}")
        print(f"Saved: {summary.saved_count}")
        print(f"New: {summary.new_count}")
        print(f"Mastered: {summary.mastered_count}")
        print(f"Struggling: {summary.struggling_count}")
        print("\nPer-word progress:")
        for item in statistics.card_progress(
            all_cards,
            sort_by=args.sort,
            state_filter=args.filter_state,
        )[:20]:
            item_accuracy = (
                f"{item.recent_accuracy:.0%}"
                if item.recent_accuracy is not None
                else "n/a"
            )
            last_reviewed = (
                item.last_reviewed_at.date().isoformat()
                if item.last_reviewed_at is not None
                else "never"
            )
            ratings = ",".join(item.rating_history[-5:]) or "none"
            print(
                f"- {item.card.term}\t{item.review_count} reviews"
                f"\t{item_accuracy}\t{ratings}\t{last_reviewed}\t{item.state}"
            )
        print("\nDifficult cards:")
        difficult = statistics.difficult_cards(all_cards)
        if difficult:
            for item in difficult:
                item_accuracy = (
                    f"{item.recent_accuracy:.0%}"
                    if item.recent_accuracy is not None
                    else "n/a"
                )
                print(f"- {item.card.term}\t{item_accuracy}\t{item.review_count} reviews")
        else:
            print("- None")
        print("\nAced cards:")
        aced = statistics.aced_cards(all_cards)
        if aced:
            for item in aced:
                item_accuracy = (
                    f"{item.recent_accuracy:.0%}"
                    if item.recent_accuracy is not None
                    else "n/a"
                )
                print(f"- {item.card.term}\t{item_accuracy}\t{item.review_count} reviews")
        else:
            print("- None")
        return
    due_cards = ReviewScheduler(
        study_log,
        daily_new_limit=args.daily_new_limit,
    ).due_cards(all_cards)
    StudyApp(
        due_cards,
        study_log,
        exclude_listening=args.exclude_listening,
        reference_cards=all_cards,
        all_cards=all_cards,
        daily_goals=daily_goals,
    ).run()


if __name__ == "__main__":
    main()
