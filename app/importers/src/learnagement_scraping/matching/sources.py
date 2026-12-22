"""Les fichiers de la comparaison : maquette, export de la base, instantanés de `ical2json.py`."""

import json
from pathlib import Path

from learnagement_scraping.matching.school_year import event_school_year


class MatchingError(Exception):
    """Fichier absent ou illisible, module ou année introuvable."""


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise MatchingError(f"Fichier illisible : {path}") from exc


def events_of_year(edt_paths: list[Path], school_year: str) -> list[dict[str, object]]:
    """Les séances de l'année dans l'instantané le plus récent qui en contient."""
    for path in sorted(edt_paths, reverse=True):
        try:
            events = json.loads(read_text(path))["evenements"]
            found = [event for event in events if event_school_year(event) == school_year]
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise MatchingError(f"Emploi du temps illisible : {path}") from exc
        if found:
            return found
    raise MatchingError(f"Aucune séance de l'année {school_year} dans les instantanés.")


def export_table(export_text: str, name: str) -> list[dict[str, str]]:
    """Une table de l'export JSON de phpMyAdmin."""
    try:
        for table in json.loads(export_text):
            if table.get("type") == "table" and table.get("name") == name:
                rows: list[dict[str, str]] = table["data"]
                return rows
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise MatchingError("Export de la base illisible.") from exc
    raise MatchingError(f"La table {name} est absente de l'export de la base.")
