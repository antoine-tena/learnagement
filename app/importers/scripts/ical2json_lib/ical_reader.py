"""Lecture, décodage et validation structurelle des fichiers iCal ADE."""

import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from learnagement_scraping import _rust


class ErreurImport(Exception):
    """Erreur nécessitant une intervention humaine."""

    def __init__(self, message, details=None):
        super().__init__(message)
        self.details = details


def lire_source(src: str) -> bytes:
    if re.match(r"^https?://", src, re.I):
        req = urllib.request.Request(src, headers={"User-Agent": "learnagement-scraper/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            raise ErreurImport(f"Téléchargement refusé : HTTP {e.code} {e.reason}", {"url": src})
        except urllib.error.URLError as e:
            raise ErreurImport(f"URL inaccessible : {e.reason}", {"url": src})
        except OSError as e:  # timeout, connexion coupée...
            raise ErreurImport(f"Erreur réseau : {e}", {"url": src})
    try:
        return Path(src).read_bytes()
    except OSError as e:
        raise ErreurImport(f"Fichier illisible : {e}", {"fichier": src})


def decoder(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ErreurImport(f"Le contenu n'est pas de l'UTF-8 valide : {e}")


def unfold(text: str) -> str:
    return _rust.unfold(text)


def unescape(s: str) -> str:
    return _rust.unescape(s)


def parse_vevents(text: str) -> list[dict]:
    return _rust.parse_vevents(text)


def parse_dt(value: str) -> datetime:
    return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def valider_ics(text: str) -> list[dict]:
    try:
        return json.loads(_rust.valider_ics_json(text))
    except ValueError as e:
        payload = json.loads(str(e))
        raise ErreurImport(payload["message"], payload.get("details")) from None


def horodatage(raw_events: list[dict]) -> str:
    """Date de l'export = plus grand DTSTAMP (ex. 20261103T201415Z -> 2026-11-03T2014Z)."""
    stamps = [e["DTSTAMP"] for e in raw_events if e.get("DTSTAMP")]
    if not stamps:
        raise ErreurImport("Aucun DTSTAMP : impossible de dater l'export.")
    return parse_dt(max(stamps)).strftime("%Y-%m-%dT%H%MZ")


def norm(s: str) -> str:
    return _rust.norm(s)
