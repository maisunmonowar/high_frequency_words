"""Stable local device identity for merge metadata."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4


class DeviceIdentity:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def id(self) -> str:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                raise ValueError("Invalid device identity file.") from error
            if not isinstance(data, dict) or not isinstance(data.get("device_id"), str):
                raise ValueError("Invalid device identity file.")
            if not data["device_id"].strip():
                raise ValueError("Invalid device identity file.")
            return data["device_id"]

        device_id = uuid4().hex
        self.path.write_text(
            json.dumps({"device_id": device_id}),
            encoding="utf-8",
        )
        return device_id
