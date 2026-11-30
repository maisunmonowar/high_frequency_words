"""Conflict-safe study snapshots and backup/restore."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .custom_cards import CustomCardStore
from .study_log import StudyLog


FORMAT = "BJT-STUDY-SNAPSHOT"
VERSION = 1


def export_snapshot(
    path: str | Path,
    study_log: StudyLog,
    custom_store: CustomCardStore,
    device_id: str,
) -> dict[str, Any]:
    snapshot = {
        "format": FORMAT,
        "version": VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "device_id": device_id,
        "lamport_clock": study_log.lamport_clock(),
        "events": study_log.events(),
        "custom_cards": [card.to_dict() for card in custom_store.all()],
    }
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return snapshot


def restore_snapshot(
    path: str | Path,
    study_log: StudyLog,
    custom_store: CustomCardStore,
    reserved_ids: set[str] | None = None,
    reserved_terms: set[str] | None = None,
) -> tuple[int, int]:
    source = Path(path)
    try:
        snapshot = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError("Invalid study snapshot JSON.") from error
    if not isinstance(snapshot, dict):
        raise ValueError("Invalid study snapshot.")
    if snapshot.get("format") != FORMAT or snapshot.get("version") != VERSION:
        raise ValueError("Unsupported or invalid study snapshot format.")
    events = snapshot.get("events")
    custom_cards = snapshot.get("custom_cards")
    if not isinstance(events, list) or not isinstance(custom_cards, list):
        raise ValueError("Invalid study snapshot contents.")

    imported_events = study_log.import_events(events)
    from .custom_cards import CardDraft

    imported_cards = custom_store.add_many(
        (CardDraft.from_dict(card) for card in custom_cards),
        reserved_ids,
        reserved_terms,
    )
    return imported_events, imported_cards
