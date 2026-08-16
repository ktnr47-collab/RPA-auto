from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

FIELDNAMES = ["id", "platform", "type", "text", "media_path", "scheduled_at", "status", "error"]


@dataclass
class PostRecord:
    id: str
    platform: str
    type: str = "text"
    text: str = ""
    media_paths: List[str] = field(default_factory=list)
    scheduled_at: Optional[str] = None
    status: str = "pending"
    error: str = ""


def load_posts(path: Path) -> List[PostRecord]:
    path = Path(path)
    if path.suffix.lower() == ".json":
        return _load_json(path)
    return _load_csv(path)


def save_posts(path: Path, records: List[PostRecord]) -> None:
    path = Path(path)
    if path.suffix.lower() == ".json":
        _save_json(path, records)
    else:
        _save_csv(path, records)


def _load_csv(path: Path) -> List[PostRecord]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [_row_to_record(row) for row in reader]


def _load_json(path: Path) -> List[PostRecord]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [_row_to_record(row) for row in data]


def _row_to_record(row: dict) -> PostRecord:
    media_raw = row.get("media_path") or ""
    if isinstance(media_raw, list):
        media_paths = [str(m).strip() for m in media_raw if str(m).strip()]
    else:
        media_paths = [m.strip() for m in str(media_raw).split(",") if m.strip()]

    return PostRecord(
        id=str(row.get("id", "")),
        platform=str(row.get("platform", "")).strip().lower(),
        type=str(row.get("type", "text")).strip().lower() or "text",
        text=row.get("text") or "",
        media_paths=media_paths,
        scheduled_at=(row.get("scheduled_at") or None),
        status=(str(row.get("status", "pending")).strip().lower() or "pending"),
        error=row.get("error") or "",
    )


def _record_to_row(r: PostRecord) -> dict:
    return {
        "id": r.id,
        "platform": r.platform,
        "type": r.type,
        "text": r.text,
        "media_path": ",".join(r.media_paths),
        "scheduled_at": r.scheduled_at or "",
        "status": r.status,
        "error": r.error,
    }


def _save_csv(path: Path, records: List[PostRecord]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for r in records:
            writer.writerow(_record_to_row(r))


def _save_json(path: Path, records: List[PostRecord]) -> None:
    rows = [_record_to_row(r) for r in records]
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
