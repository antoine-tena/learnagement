"""Décodage, validation et normalisation d'un calendrier iCal ADE."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

_REQUIRED_FIELDS = ("UID", "SUMMARY", "DTSTART", "DTEND")
_CAMPUS_TIME_ZONE = ZoneInfo("Europe/Paris")


class IcalValidationError(Exception):
    """Erreur de format ou de contenu d'un fichier iCal."""


@dataclass(frozen=True)
class NormalizedTimetable:
    """Emploi du temps normalisé et son empreinte de contenu."""

    events: list[dict[str, str]]
    content_sha256: str

    @property
    def event_count(self) -> int:
        return len(self.events)


def decode_ics(data: bytes) -> str:
    """Décode les octets UTF-8 (avec éventuel BOM) d'un fichier iCal."""
    if not data or not data.strip():
        raise IcalValidationError("Contenu iCal vide.")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise IcalValidationError(f"Encodage UTF-8 invalide : {exc}") from exc


def unfold_lines(text: str) -> list[str]:
    """Déplie les lignes RFC 5545 continuées par un espace ou une tabulation."""
    unfolded = re.sub(r"\r?\n[ \t]", "", text)
    return unfolded.splitlines()


def unescape_text(value: str) -> str:
    """Restaure les séquences échappées iCal (\\n, \\,, \\;, \\\\)."""
    return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) in "nN" else m.group(1), value)


def parse_ics_datetime(value: str) -> datetime:
    """Analyse une date ou date-heure iCal (UTC, locale au campus ou journée entière)."""
    raw = value.strip()
    if raw.endswith("Z"):
        return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    if "T" in raw:
        local = datetime.strptime(raw, "%Y%m%dT%H%M%S").replace(tzinfo=_CAMPUS_TIME_ZONE)
        return local.astimezone(UTC)
    parsed_date = datetime.strptime(raw, "%Y%m%d").date()
    return datetime.combine(parsed_date, datetime.min.time(), tzinfo=UTC)


def _extract_vevents(lines: list[str]) -> list[dict[str, str]]:
    events: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in lines:
        stripped = line.strip()
        if stripped == "BEGIN:VEVENT":
            current = {}
        elif stripped == "END:VEVENT":
            if current is not None:
                events.append(current)
            current = None
        elif current is not None and ":" in line:
            name, value = line.split(":", 1)
            prop = name.split(";", 1)[0].strip().upper()
            current[prop] = value.strip()
    return events


def _normalize_event(raw: dict[str, str], index: int) -> dict[str, str]:
    uid = raw.get("UID", "?")
    for field in _REQUIRED_FIELDS:
        if not raw.get(field):
            raise IcalValidationError(f"Événement #{index} ({uid}) : champ {field} manquant.")
    try:
        start_dt = parse_ics_datetime(raw["DTSTART"])
        end_dt = parse_ics_datetime(raw["DTEND"])
    except ValueError as exc:
        raise IcalValidationError(f"Événement #{index} ({uid}) : date invalide ({exc}).") from exc
    if end_dt <= start_dt:
        raise IcalValidationError(f"Événement #{index} ({uid}) : fin <= début.")

    return {
        "uid": unescape_text(raw["UID"]),
        "summary": unescape_text(raw["SUMMARY"]),
        "dtstart": start_dt.isoformat(),
        "dtend": end_dt.isoformat(),
        "location": unescape_text(raw.get("LOCATION", "")),
        "description": unescape_text(raw.get("DESCRIPTION", "")),
        "categories": unescape_text(raw.get("CATEGORIES", "")),
    }


def parse_and_normalize_ics(data: bytes) -> NormalizedTimetable:
    """Valide et normalise un export iCal ADE en ignorant les métadonnées volatiles."""
    text = decode_ics(data)
    stripped = text.strip()
    if not stripped.startswith("BEGIN:VCALENDAR") or not stripped.endswith("END:VCALENDAR"):
        raise IcalValidationError(
            "Le contenu reçu n'est pas un calendrier iCal (VCALENDAR absent)."
        )

    raw_events = _extract_vevents(unfold_lines(text))
    if not raw_events:
        raise IcalValidationError("Le calendrier iCal ne contient aucun événement (VEVENT).")

    normalized = [_normalize_event(ev, i) for i, ev in enumerate(raw_events)]
    normalized.sort(
        key=lambda ev: (ev["dtstart"], ev["dtend"], ev["uid"], ev["summary"], ev["location"])
    )
    payload = json.dumps(normalized, sort_keys=True, ensure_ascii=False).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    return NormalizedTimetable(events=normalized, content_sha256=digest)


def sanitize_filiere_name(filiere: str) -> str:
    """Nettoie un nom de filière pour un usage sûr comme nom de dossier."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", filiere.strip())
    if not cleaned:
        raise IcalValidationError("Nom de filière vide après nettoyage.")
    return cleaned


def is_valid_date_string(value: str) -> bool:
    """Vérifie qu'une chaîne correspond à YYYY-MM-DD."""
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
