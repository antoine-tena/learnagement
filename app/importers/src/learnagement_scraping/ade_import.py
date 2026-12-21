"""Envoie à l'API le dernier instantané de chaque agenda ADE (learnagement#T-110)."""

import json
from pathlib import Path


class SnapshotError(Exception):
    """Instantané absent, illisible, vide ou incomplet : rien n'est envoyé."""


def latest_pointers(snapshots_dir: Path) -> list[Path]:
    """Un `latest.json` par agenda."""
    return sorted(snapshots_dir.glob("*/latest.json"))


def _read_object(path: Path) -> dict[str, object]:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SnapshotError(f"Instantané illisible : {path}") from exc
    if not isinstance(content, dict):
        raise SnapshotError(f"Instantané illisible : {path}")
    return content


def _session(event: dict[str, str]) -> dict[str, str]:
    return {
        "uid": event["uid"],
        "summary": event["summary"],
        "description": event.get("description", ""),
        "start": event["dtstart"],
        "end": event["dtend"],
    }


def load_snapshot(pointer: Path) -> dict[str, object]:
    """Le corps de la requête d'import pour le dernier instantané d'un agenda."""
    latest = _read_object(pointer)
    path = pointer.parent / str(latest.get("snapshot", "")) / "edt.json"
    content = _read_object(path)
    meta, events = content.get("meta"), content.get("events")
    if not isinstance(meta, dict) or not isinstance(events, list) or not events:
        raise SnapshotError(f"Instantané vide ou incomplet : {path}")
    if meta.get("event_count") != len(events):
        raise SnapshotError(f"Instantané incomplet ({len(events)} événements lus) : {path}")
    try:
        return {
            "calendar": meta["filiere"],
            "snapshot_at": meta["generated_at"],
            "sessions": [_session(event) for event in events],
        }
    except (KeyError, TypeError, AttributeError) as exc:
        raise SnapshotError(f"Instantané incomplet : {path}") from exc
