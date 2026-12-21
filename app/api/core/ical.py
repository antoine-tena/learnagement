"""Lecture tolérante d'un agenda iCal : les séances à afficher, sans les entrées illisibles."""

import re
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel

from core.clock import CAMPUS_TIME_ZONE

_FOLDED_LINE_PATTERN = re.compile(r"\r?\n[ \t]")
_ESCAPED_CHARACTER_PATTERN = re.compile(r"\\(.)")
_TIME_ZONE_PATTERN = re.compile(r';TZID="?([^";:]+)', re.IGNORECASE)
_DAY_FORMAT = "%Y%m%d"
_INSTANT_FORMAT = "%Y%m%dT%H%M%S"


class CalendarEvent(BaseModel):
    """Une séance d'agenda, ses bornes en UTC."""

    title: str
    start: datetime
    end: datetime
    location: str
    description: str


class InvalidCalendarError(ValueError):
    """Le contenu reçu n'est pas un agenda iCal."""


def _unescape(text: str) -> str:
    return _ESCAPED_CHARACTER_PATTERN.sub(
        lambda match: "\n" if match[1] in "nN" else match[1], text
    )


def _time_zone(parameters: str) -> ZoneInfo:
    """Le fuseau écrit dans la propriété ; l'heure du campus s'il est absent ou inconnu."""
    match = _TIME_ZONE_PATTERN.search(parameters)
    if match is None:
        return CAMPUS_TIME_ZONE
    try:
        return ZoneInfo(match[1])
    except ZoneInfoNotFoundError, ValueError:
        return CAMPUS_TIME_ZONE


def _parse_instant(parameters: str, text: str) -> datetime:
    if text.endswith("Z"):
        return datetime.strptime(text[:-1], _INSTANT_FORMAT).replace(tzinfo=UTC)
    local_format = _INSTANT_FORMAT if "T" in text else _DAY_FORMAT
    local_time = datetime.strptime(text, local_format).replace(tzinfo=_time_zone(parameters))
    return local_time.astimezone(UTC)


def _build_event(properties: dict[str, tuple[str, str]]) -> CalendarEvent | None:
    """La séance, ou rien si ses dates manquent, sont illisibles ou se contredisent."""
    try:
        start = _parse_instant(*properties["DTSTART"])
        end = _parse_instant(*properties["DTEND"])
    except KeyError, ValueError:
        return None
    if end <= start:
        return None
    texts = {name: _unescape(text) for name, (_, text) in properties.items()}
    return CalendarEvent(
        title=texts.get("SUMMARY", ""),
        start=start,
        end=end,
        location=texts.get("LOCATION", ""),
        description=texts.get("DESCRIPTION", "").strip(),
    )


def parse_calendar(content: str) -> list[CalendarEvent]:
    """Les séances d'un agenda iCal, de la plus ancienne à la plus récente."""
    if not content.lstrip("\ufeff \r\n").startswith("BEGIN:VCALENDAR"):
        raise InvalidCalendarError("BEGIN:VCALENDAR absent")
    events: list[CalendarEvent] = []
    properties: dict[str, tuple[str, str]] | None = None
    for line in _FOLDED_LINE_PATTERN.sub("", content).splitlines():
        if line == "BEGIN:VEVENT":
            properties = {}
        elif line == "END:VEVENT" and properties is not None:
            event = _build_event(properties)
            if event is not None:
                events.append(event)
            properties = None
        elif properties is not None and ":" in line:
            declaration, _, text = line.partition(":")
            name, separator, parameters = declaration.partition(";")
            # La première gagne : une alarme (VALARM) redéclare DESCRIPTION dans la séance.
            properties.setdefault(name.upper(), (separator + parameters, text.strip()))
    return sorted(events, key=lambda event: event.start)
