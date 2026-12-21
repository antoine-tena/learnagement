"""Téléchargement d'un agenda iCal par l'API, sans passer par un tiers.

Le lien d'un agenda vaut un mot de passe : il n'est ni journalisé, ni répété dans une erreur.
Seuls les hôtes de `CALENDAR_ALLOWED_HOSTS` sont joints, et aucune redirection n'est suivie :
un lien saisi par un utilisateur ne doit pas faire lire à l'API une adresse interne.
"""

import os
import time
from urllib.parse import urlsplit, urlunsplit

import httpx

from core.ical import CalendarEvent, InvalidCalendarError, parse_calendar

ALLOWED_HOSTS_ENV = "CALENDAR_ALLOWED_HOSTS"
DEFAULT_ALLOWED_HOSTS = "ade-usmb-ro.grenet.fr"
CALENDAR_SCHEMES = frozenset({"http", "https", "webcal"})
DOWNLOAD_TIMEOUT_SECONDS = 20.0
CALENDAR_MAX_BYTES = 5_000_000
CACHE_MAX_AGE_SECONDS = 600
CACHE_MAX_COUNT = 500

_events_by_url: dict[str, tuple[float, list[CalendarEvent]]] = {}


class CalendarLinkRefusedError(ValueError):
    """Le lien ne mène pas à un agenda autorisé."""


class CalendarUnavailableError(RuntimeError):
    """L'agenda n'a pas pu être lu."""


def allowed_hosts() -> frozenset[str]:
    """Les hôtes d'agenda que l'API peut joindre."""
    hosts = os.getenv(ALLOWED_HOSTS_ENV, "").strip() or DEFAULT_ALLOWED_HOSTS
    return frozenset(host.strip().lower() for host in hosts.split(",") if host.strip())


def secure_calendar_url(url: str) -> str:
    """Le lien en HTTPS vers un hôte autorisé ; sinon `CalendarLinkRefusedError`."""
    try:
        parts = urlsplit(url.strip())
        has_custom_port = parts.port is not None
    except ValueError as error:
        raise CalendarLinkRefusedError("Lien d'agenda illisible") from error
    host = (parts.hostname or "").lower()
    if parts.scheme not in CALENDAR_SCHEMES or has_custom_port or host not in allowed_hosts():
        raise CalendarLinkRefusedError("Hôte d'agenda non autorisé")
    return urlunsplit(("https", host, parts.path, parts.query, ""))


def _download(url: str) -> str:
    content = bytearray()
    deadline = time.monotonic() + DOWNLOAD_TIMEOUT_SECONDS
    try:
        with httpx.stream(
            "GET", url, timeout=DOWNLOAD_TIMEOUT_SECONDS, follow_redirects=False
        ) as response:
            if response.status_code != httpx.codes.OK:
                raise CalendarUnavailableError(f"HTTP {response.status_code}")
            for chunk in response.iter_bytes():
                content += chunk
                if len(content) > CALENDAR_MAX_BYTES or time.monotonic() > deadline:
                    raise CalendarUnavailableError("Agenda trop long à lire")
    except httpx.HTTPError as error:
        raise CalendarUnavailableError(type(error).__name__) from None
    return content.decode("utf-8", errors="replace")


def fetch_calendar_events(url: str) -> list[CalendarEvent]:
    """Les séances de l'agenda, gardées dix minutes en mémoire pour ne pas solliciter ADE."""
    secure_url = secure_calendar_url(url)
    now = time.monotonic()
    cached = _events_by_url.get(secure_url)
    if cached is not None and now - cached[0] < CACHE_MAX_AGE_SECONDS:
        return cached[1]
    try:
        events = parse_calendar(_download(secure_url))
    except InvalidCalendarError as error:
        raise CalendarUnavailableError(str(error)) from None
    if len(_events_by_url) >= CACHE_MAX_COUNT:
        _events_by_url.clear()
    _events_by_url[secure_url] = (now, events)
    return events
