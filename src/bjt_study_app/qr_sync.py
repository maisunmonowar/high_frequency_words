"""Chunked QR export and resumable event import."""

from __future__ import annotations

import base64
import binascii
import gzip
import hashlib
import io
import json
import re
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

import qrcode
import zxingcpp
from PIL import Image

from .study_log import StudyLog

_PROTOCOL = "BJTQR1"
_CHUNK_SIZE = 1200
_MAX_FRAMES = 10_000
_MAX_PACKET_BYTES = 50 * 1024 * 1024
_FRAME_PATTERN = re.compile(
    r"^BJTQR1\|([0-9a-f]{32})\|([1-9][0-9]*)\|([1-9][0-9]*)\|"
    r"([0-9a-f]{64})\|([A-Za-z0-9_-]+)$"
)


@dataclass(frozen=True)
class QRImportResult:
    batch_id: str
    received_frames: int
    total_frames: int
    missing_frames: tuple[int, ...]
    imported_events: int | None


def export_qr_frames(
    events: Sequence[dict[str, Any]],
    output_directory: str | Path,
) -> list[Path]:
    if not events:
        raise ValueError("There are no study events to export.")

    packet = json.dumps(
        list(events),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    compressed = gzip.compress(packet, mtime=0)
    encoded = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    chunks = [
        encoded[index:index + _CHUNK_SIZE]
        for index in range(0, len(encoded), _CHUNK_SIZE)
    ]
    if len(chunks) > _MAX_FRAMES:
        raise ValueError("The study event packet is too large to export as QR frames.")

    batch_id = uuid4().hex
    checksum = hashlib.sha256(packet).hexdigest()
    directory = Path(output_directory)
    directory.mkdir(parents=True, exist_ok=True)
    image_paths: list[Path] = []
    total = len(chunks)
    for index, chunk in enumerate(chunks, start=1):
        payload = f"{_PROTOCOL}|{batch_id}|{index}|{total}|{checksum}|{chunk}"
        code = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=4,
        )
        code.add_data(payload)
        code.make(fit=True)
        image = code.make_image(fill_color="black", back_color="white")
        image_path = directory / f"{batch_id}-{index:05d}-of-{total:05d}.png"
        image.save(image_path)
        image_paths.append(image_path)
    return image_paths


def import_qr_images(
    image_paths: Sequence[str | Path],
    inbox_directory: str | Path,
    study_log: StudyLog,
) -> list[QRImportResult]:
    if not image_paths:
        raise ValueError("Provide at least one QR image.")

    scanned_frames: list[tuple[str, str, int, int, str]] = []
    for image_path in image_paths:
        path = Path(image_path)
        try:
            with Image.open(path) as image:
                barcodes = zxingcpp.read_barcodes(
                    image,
                    formats=zxingcpp.BarcodeFormat.QRCode,
                )
        except (OSError, ValueError) as error:
            raise ValueError(f"Could not read QR image '{path}': {error}") from error
        if not barcodes:
            raise ValueError(f"No QR code was found in '{path}'.")
        for barcode in barcodes:
            scanned_frames.append(_parse_frame(barcode.text))

    inbox = Path(inbox_directory)
    inbox.mkdir(parents=True, exist_ok=True)
    batch_ids: set[str] = set()
    for frame_text, batch_id, index, _, _ in scanned_frames:
        batch_ids.add(batch_id)
        frame_path = inbox / f"{batch_id}-{index:05d}.frame"
        if frame_path.exists():
            saved_frame = frame_path.read_text(encoding="utf-8")
            if saved_frame != frame_text:
                raise ValueError(
                    f"Conflicting QR frame {index} for batch '{batch_id}'."
                )
        else:
            frame_path.write_text(frame_text, encoding="utf-8")

    results: list[QRImportResult] = []
    for batch_id in sorted(batch_ids):
        stored_frames: dict[int, tuple[int, str, str]] = {}
        for frame_path in inbox.glob(f"{batch_id}-*.frame"):
            frame = _parse_frame(frame_path.read_text(encoding="utf-8"))
            _, parsed_batch_id, index, total, checksum = frame
            if parsed_batch_id != batch_id:
                raise ValueError(f"Invalid frame stored for batch '{batch_id}'.")
            chunk = frame[0].rsplit("|", 1)[1]
            if index in stored_frames:
                previous = stored_frames[index]
                if previous != (total, checksum, chunk):
                    raise ValueError(
                        f"Conflicting QR frame {index} for batch '{batch_id}'."
                    )
            stored_frames[index] = (total, checksum, chunk)

        totals = {frame[0] for frame in stored_frames.values()}
        checksums = {frame[1] for frame in stored_frames.values()}
        if len(totals) != 1 or len(checksums) != 1:
            raise ValueError(f"Inconsistent QR frame metadata for batch '{batch_id}'.")
        total = totals.pop()
        checksum = checksums.pop()
        missing = tuple(index for index in range(1, total + 1) if index not in stored_frames)
        if missing:
            results.append(
                QRImportResult(batch_id, len(stored_frames), total, missing, None)
            )
            continue

        encoded = "".join(stored_frames[index][2] for index in range(1, total + 1))
        try:
            events = _decode_packet(encoded, checksum)
        except ValueError:
            for frame_path in inbox.glob(f"{batch_id}-*.frame"):
                frame_path.unlink()
            raise
        imported_count = study_log.import_events(events)
        for frame_path in inbox.glob(f"{batch_id}-*.frame"):
            frame_path.unlink()
        results.append(QRImportResult(batch_id, total, total, (), imported_count))
    return results


def _parse_frame(text: str) -> tuple[str, str, int, int, str]:
    match = _FRAME_PATTERN.fullmatch(text)
    if match is None:
        raise ValueError("The image contains a QR code that is not a BJT study packet.")
    batch_id, index_text, total_text, checksum, chunk = match.groups()
    index = int(index_text)
    total = int(total_text)
    if total > _MAX_FRAMES or index > total or len(chunk) > _CHUNK_SIZE:
        raise ValueError("The QR frame contains invalid packet limits.")
    return text, batch_id, index, total, checksum


def _decode_packet(encoded: str, expected_checksum: str) -> list[dict[str, Any]]:
    try:
        padding = "=" * (-len(encoded) % 4)
        compressed = base64.urlsafe_b64decode(encoded + padding)
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as packet_file:
            packet = packet_file.read(_MAX_PACKET_BYTES + 1)
            if len(packet) > _MAX_PACKET_BYTES:
                raise ValueError("The decompressed study packet exceeds the size limit.")
        if hashlib.sha256(packet).hexdigest() != expected_checksum:
            raise ValueError("The study packet checksum does not match.")
        events = json.loads(packet)
    except (
        OSError,
        EOFError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        binascii.Error,
        zlib.error,
    ) as error:
        raise ValueError(f"The study packet is invalid: {error}") from error
    if not isinstance(events, list) or any(not isinstance(event, dict) for event in events):
        raise ValueError("The study packet must contain a list of study events.")
    return events
