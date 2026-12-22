"""L'année scolaire d'une séance : celle du projet ADE, sinon celle de sa date."""

import re
from datetime import date

SCHOOL_YEAR_START_MONTH = 9
SCHOOL_YEAR_PATTERN = re.compile(r"^(\d{4})-(\d{4})$")
# « ADE60 » puis l'hexadécimal de « Savoie2026-2027-<activité>-<i>-<j> ».
ADE_UID_PATTERN = re.compile(r"^ADE60((?:[0-9a-fA-F]{2})+)$")
ADE_PROJECT_PATTERN = re.compile(r"(\d{4}-\d{4})-\d+-\d+-\d+$")


def is_school_year(label: str) -> bool:
    found = SCHOOL_YEAR_PATTERN.match(label)
    return found is not None and int(found[2]) == int(found[1]) + 1


def school_year_of_day(day: date) -> str:
    first = day.year if day.month >= SCHOOL_YEAR_START_MONTH else day.year - 1
    return f"{first}-{first + 1}"


def _ade_project_year(uid: str) -> str | None:
    encoded = ADE_UID_PATTERN.match(uid)
    if encoded is None:
        return None
    decoded = bytes.fromhex(encoded[1]).decode("ascii", errors="replace")
    project = ADE_PROJECT_PATTERN.search(decoded)
    return project[1] if project else None


def event_school_year(event: dict[str, object]) -> str:
    """`debut` est à l'heure de Paris : ses dix premiers caractères sont le jour du campus."""
    project_year = _ade_project_year(str(event.get("uid") or ""))
    return project_year or school_year_of_day(date.fromisoformat(str(event["debut"])[:10]))
