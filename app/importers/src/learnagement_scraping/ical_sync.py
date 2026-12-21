"""Synchronisation nocturne des emplois du temps ADE (iCal) vers snapshots JSON."""

from __future__ import annotations

import http.client
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from learnagement_scraping.ical_parser import (
    IcalValidationError,
    parse_and_normalize_ics,
    sanitize_filiere_name,
)

LOGGER = logging.getLogger("learnagement.ical_sync")
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_SECRET_PARAM_RE = re.compile(r"(token|password|passwd|secret|key|auth)=([^&\s]+)", re.IGNORECASE)
_SECRET_PARAM_NAME_RE = re.compile(r"(token|password|passwd|secret|key|auth)", re.IGNORECASE)


class IcalSyncError(Exception):
    """Erreur de chargement ou de téléchargement lors de la synchronisation iCal."""


@dataclass(frozen=True)
class FiliereSyncResult:
    """Résultat de synchronisation pour une filière."""

    filiere: str
    status: str  # "updated" | "unchanged" | "error"
    event_count: int = 0
    snapshot_dir: Path | None = None
    error: str = ""


@dataclass(frozen=True)
class SyncReport:
    """Bilan global d'une passe de synchronisation."""

    results: list[FiliereSyncResult]
    alert_sent: bool = False

    @property
    def has_errors(self) -> bool:
        return any(r.status == "error" for r in self.results)


def redact_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    """Masque toute URL ou jeton secret dans un message avant journalisation ou alerte."""
    masked = text
    for secret in secrets:
        if not secret:
            continue
        masked = masked.replace(secret, "[REDACTED]")
        parsed = urllib.parse.urlsplit(secret)
        if parsed.query:
            masked = masked.replace(parsed.query, "[REDACTED]")
            for key, value in urllib.parse.parse_qsl(parsed.query):
                if _SECRET_PARAM_NAME_RE.search(key) and len(value) >= 4:
                    masked = masked.replace(value, "[REDACTED]")
    masked = _URL_RE.sub("[REDACTED]", masked)
    return _SECRET_PARAM_RE.sub(r"\1=[REDACTED]", masked)


def load_links_file(path: Path) -> dict[str, str]:
    """Lit le fichier JSON hors-dépôt associant chaque filière à son URL iCal secrète."""
    try:
        if not path.exists():
            raise IcalSyncError(f"Fichier des liens iCal absent ({path.name}).")
        if path.is_dir():
            raise IcalSyncError(f"Chemin des liens iCal invalide ({path.name} est un dossier).")
        raw_text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise IcalSyncError(f"Encodage UTF-8 invalide dans {path.name}.") from exc
    except OSError as exc:
        raise IcalSyncError(f"Fichier des liens iCal illisible ({path.name}) : {exc}") from exc
    if not raw_text.strip():
        raise IcalSyncError(f"Fichier des liens iCal vide ({path.name}).")
    try:
        loaded = json.loads(raw_text)
    except ValueError as exc:
        raise IcalSyncError(f"JSON invalide dans {path.name} : {exc}") from exc
    if not isinstance(loaded, dict) or not loaded:
        raise IcalSyncError(f"{path.name} doit contenir un objet JSON non vide {{filiere: url}}.")

    links: dict[str, str] = {}
    for filiere, url in loaded.items():
        if not isinstance(filiere, str) or not filiere.strip():
            raise IcalSyncError("Nom de filière invalide dans le fichier des liens.")
        if not isinstance(url, str) or not re.match(r"^https?://", url.strip(), re.IGNORECASE):
            raise IcalSyncError(f"URL iCal invalide pour la filière {filiere}.")
        links[filiere.strip()] = url.strip()
    return links


def fetch_ics(url: str, *, timeout: int = 30) -> bytes:
    """Télécharge un flux iCal sans jamais exposer l'URL ni ses jetons en cas d'erreur."""
    req = urllib.request.Request(url, headers={"User-Agent": "learnagement-ical-sync/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = bytes(response.read())
    except urllib.error.HTTPError as exc:
        reason = redact_secrets(str(exc.reason), [url])
        raise IcalSyncError(f"Téléchargement refusé : HTTP {exc.code} {reason}") from exc
    except urllib.error.URLError as exc:
        reason = redact_secrets(str(exc.reason), [url])
        raise IcalSyncError(f"URL inaccessible : {reason}") from exc
    except (http.client.HTTPException, OSError, ValueError) as exc:
        detail = redact_secrets(str(exc), [url])
        raise IcalSyncError(f"Erreur réseau : {detail}") from exc

    if not data or not data.strip():
        raise IcalSyncError("Réponse vide reçue depuis ADE.")
    return data


def _read_latest_sha256(filiere_dir: Path) -> str | None:
    latest_path = filiere_dir / "latest.json"
    if not latest_path.is_file():
        return None
    try:
        data = json.loads(latest_path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    sha = data.get("content_sha256") if isinstance(data, dict) else None
    return sha if isinstance(sha, str) else None


def _write_json_atomic(path: Path, payload: object) -> None:
    tmp_path = path.with_suffix(f"{path.suffix}.tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def _unique_snapshot_dir(filiere_dir: Path, now: datetime) -> Path:
    base = now.astimezone(UTC).strftime("%Y-%m-%dT%H%M%SZ")
    candidate = filiere_dir / base
    suffix = 1
    while candidate.exists():
        candidate = filiere_dir / f"{base}_{suffix}"
        suffix += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def sync_filiere(
    filiere: str,
    url: str,
    snapshots_dir: Path,
    *,
    fetch_fn: Callable[[str], bytes] | None = None,
    now_fn: Callable[[], datetime] | None = None,
) -> FiliereSyncResult:
    """Relit un lien iCal et n'écrit un nouvel instantané qu'en cas de changement."""
    clock = now_fn or (lambda: datetime.now(UTC))
    fetcher = fetch_fn or fetch_ics
    try:
        filiere_dir = snapshots_dir / sanitize_filiere_name(filiere)
        raw_bytes = fetcher(url)
        timetable = parse_and_normalize_ics(raw_bytes)
    except (IcalSyncError, IcalValidationError) as exc:
        return FiliereSyncResult(
            filiere=filiere,
            status="error",
            error=redact_secrets(str(exc), [url]),
        )

    previous_sha = _read_latest_sha256(filiere_dir)
    if previous_sha == timetable.content_sha256:
        return FiliereSyncResult(
            filiere=filiere,
            status="unchanged",
            event_count=timetable.event_count,
        )

    now = clock()
    snap_dir = _unique_snapshot_dir(filiere_dir, now)
    (snap_dir / "edt.ics").write_bytes(raw_bytes)
    _write_json_atomic(
        snap_dir / "edt.json",
        {
            "meta": {
                "filiere": filiere,
                "generated_at": now.astimezone(UTC).isoformat(timespec="seconds"),
                "content_sha256": timetable.content_sha256,
                "event_count": timetable.event_count,
            },
            "events": timetable.events,
        },
    )
    _write_json_atomic(
        filiere_dir / "latest.json",
        {
            "filiere": filiere,
            "snapshot": snap_dir.name,
            "content_sha256": timetable.content_sha256,
            "updated_at": now.astimezone(UTC).isoformat(timespec="seconds"),
            "event_count": timetable.event_count,
        },
    )
    return FiliereSyncResult(
        filiere=filiere,
        status="updated",
        event_count=timetable.event_count,
        snapshot_dir=snap_dir,
    )


def send_alert(
    alert_url: str,
    message: str,
    *,
    secrets: Iterable[str] = (),
    timeout: int = 30,
) -> bool:
    """Envoie une alerte POST (format BACKUP_ALERT_URL / T-70) sans fuiter de secrets."""
    target = alert_url.strip()
    if not target:
        return False
    all_secrets = [*secrets, target]
    safe_message = redact_secrets(message, all_secrets)
    body = urllib.parse.urlencode({"message": f"Learnagement : {safe_message}"}).encode("utf-8")
    req = urllib.request.Request(
        target,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout):
            return True
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as exc:
        LOGGER.warning("Alerte non envoyée (%s)", redact_secrets(str(exc), all_secrets))
        return False


def sync_all(
    links_file: Path,
    snapshots_dir: Path,
    *,
    alert_url: str = "",
    fetch_fn: Callable[[str], bytes] | None = None,
    now_fn: Callable[[], datetime] | None = None,
) -> SyncReport:
    """Synchronise toutes les filières configurées et alerte en cas d'échec."""
    links = load_links_file(links_file)
    results: list[FiliereSyncResult] = []
    for filiere, url in sorted(links.items()):
        res = sync_filiere(filiere, url, snapshots_dir, fetch_fn=fetch_fn, now_fn=now_fn)
        results.append(res)
        if res.status == "updated":
            LOGGER.info("iCal %s : nouvel instantané (%d événements)", filiere, res.event_count)
        elif res.status == "unchanged":
            LOGGER.info("iCal %s : inchangé (%d événements)", filiere, res.event_count)
        else:
            LOGGER.error("iCal %s : ÉCHEC (%s)", filiere, res.error)

    alert_sent = False
    errors = [r for r in results if r.status == "error"]
    if errors:
        details = "; ".join(f"{r.filiere}: {r.error}" for r in errors)
        alert_sent = send_alert(
            alert_url,
            f"synchronisation ADE iCal en échec ({details})",
            secrets=links.values(),
        )
    return SyncReport(results=results, alert_sent=alert_sent)
