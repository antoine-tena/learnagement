"""Exécution nocturne en conteneur (daemon, once, health) de la synchro ADE iCal."""

from __future__ import annotations

import logging
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from learnagement_scraping.ical_sync import (
    LOGGER,
    IcalSyncError,
    redact_secrets,
    send_alert,
    sync_all,
)

_ENABLED_VALUES = {"1", "true", "yes", "y", "on", "oui"}


def _seconds_until(hhmm: str, now: datetime | None = None) -> int:
    hour_s, min_s = hhmm.strip().split(":", 1)
    hour, minute = int(hour_s), int(min_s)
    current = now or datetime.now().astimezone()
    target = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= current:
        target += timedelta(days=1)
    return max(1, int((target - current).total_seconds()))


def _run_once_with_state(
    links_file: Path, snapshots_dir: Path, state_dir: Path, alert_url: str
) -> int:
    state_dir.mkdir(parents=True, exist_ok=True)
    try:
        report = sync_all(links_file, snapshots_dir, alert_url=alert_url)
    except IcalSyncError as exc:
        msg = redact_secrets(str(exc))
        LOGGER.error("Synchronisation iCal impossible : %s", msg)
        send_alert(alert_url, f"synchronisation ADE iCal impossible ({msg})")
        (state_dir / "last_error").write_text(f"{int(time.time())} {msg}\n", encoding="utf-8")
        return 1

    if report.has_errors:
        failed = ", ".join(r.filiere for r in report.results if r.status == "error")
        (state_dir / "last_error").write_text(
            f"{int(time.time())} échec : {failed}\n", encoding="utf-8"
        )
        return 1

    (state_dir / "last_success").write_text(f"{int(time.time())}\n", encoding="utf-8")
    (state_dir / "last_error").unlink(missing_ok=True)
    return 0


def check_health(state_dir: Path, *, enabled: bool, max_age_hours: int = 26) -> int:
    """Sonde de santé du conteneur : 0 si désactivé ou dernière passe récente sans erreur."""
    if not enabled:
        return 0
    if (state_dir / "last_error").exists():
        return 1
    success_file = state_dir / "last_success"
    if not success_file.is_file():
        return 1
    try:
        last_ts = int(success_file.read_text(encoding="utf-8").strip())
    except OSError, ValueError:
        return 1
    return 0 if (time.time() - last_ts) < max_age_hours * 3600 else 1


def _env_enabled() -> bool:
    return os.environ.get("ADE_ICAL_SYNC", "false").strip().lower() in _ENABLED_VALUES


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée conteneur : once | daemon | health."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [ical-sync] %(message)s")
    mode = (argv if argv is not None else sys.argv[1:])[:1]
    cmd = mode[0] if mode else "once"

    links_file = Path(
        os.environ.get("ADE_ICAL_LINKS_FILE") or "/etc/learnagement/ade_ical_links.json"
    )
    snapshots_dir = Path(os.environ.get("ADE_ICAL_SNAPSHOTS_DIR", "snapshots"))
    state_dir = Path(os.environ.get("ADE_ICAL_STATE_DIR", "/state"))
    alert_url = os.environ.get("ADE_ICAL_ALERT_URL") or os.environ.get("BACKUP_ALERT_URL", "")
    sync_at = os.environ.get("ADE_ICAL_SYNC_AT", "03:00")
    max_age = int(os.environ.get("ADE_ICAL_MAX_AGE_HOURS", "26"))

    if cmd == "health":
        return check_health(state_dir, enabled=_env_enabled(), max_age_hours=max_age)
    if cmd == "once":
        return _run_once_with_state(links_file, snapshots_dir, state_dir, alert_url)
    if cmd == "daemon":
        if not _env_enabled():
            LOGGER.info("Synchronisation ADE iCal désactivée (ADE_ICAL_SYNC != true).")
            while True:
                time.sleep(3600)
        if not (state_dir / "last_success").is_file():
            _run_once_with_state(links_file, snapshots_dir, state_dir, alert_url)
        while True:
            delay = _seconds_until(sync_at)
            LOGGER.info(
                "Prochaine synchronisation ADE iCal dans %d min (à %s)", delay // 60, sync_at
            )
            time.sleep(delay)
            _run_once_with_state(links_file, snapshots_dir, state_dir, alert_url)
    print(
        "Usage : python -m learnagement_scraping.ical_daemon [once|daemon|health]",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
