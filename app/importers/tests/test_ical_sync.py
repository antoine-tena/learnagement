"""Tests unitaires de la synchronisation nocturne ADE iCal (secrets, instantanés, alertes)."""

from __future__ import annotations

import email.message
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import pytest
from click.testing import CliRunner

from learnagement_scraping import ical_daemon, ical_sync
from learnagement_scraping.cli import cli

SECRET_TOKEN = "super-secret-ade-token-987654"
SECRET_URL = f"https://ade.univ-smb.fr/jsp/custom/modules/plannings/anonymous_cal.jsp?token={SECRET_TOKEN}&projectId=1"

ICS_V1 = (
    b"BEGIN:VCALENDAR\r\n"
    b"VERSION:2.0\r\n"
    b"BEGIN:VEVENT\r\n"
    b"UID:ev-1\r\n"
    b"DTSTAMP:20261210T010000Z\r\n"
    b"DTSTART:20261211T080000Z\r\n"
    b"DTEND:20261211T100000Z\r\n"
    b"SUMMARY:Algo CM\r\n"
    b"LOCATION:A-C215\r\n"
    b"END:VEVENT\r\n"
    b"END:VCALENDAR\r\n"
)

ICS_V1_NEW_DTSTAMP = ICS_V1.replace(b"20261210T010000Z", b"20261211T030000Z")
ICS_V2 = ICS_V1.replace(b"LOCATION:A-C215", b"LOCATION:A-B120")
ICS_EMPTY_CAL = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n"


def _write_links(tmp_path: Path, mapping: dict[str, str]) -> Path:
    path = tmp_path / "ade_ical_links.json"
    path.write_text(json.dumps(mapping), encoding="utf-8")
    return path


def test_redact_secrets_masks_urls_and_tokens() -> None:
    msg = f"Erreur sur {SECRET_URL} avec key=abc123"
    redacted = ical_sync.redact_secrets(msg, [SECRET_URL])
    assert SECRET_TOKEN not in redacted
    assert SECRET_URL not in redacted
    assert "abc123" not in redacted
    assert "[REDACTED]" in redacted


def test_fetch_ics_never_leaks_secret_url_on_http_or_url_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_http_error(req: object, timeout: int = 30) -> object:
        raise urllib.error.HTTPError(
            SECRET_URL,
            403,
            f"Forbidden for {SECRET_URL}",
            email.message.Message(),
            BytesIO(b""),
        )

    monkeypatch.setattr(urllib.request, "urlopen", raise_http_error)
    with pytest.raises(ical_sync.IcalSyncError) as exc_info:
        ical_sync.fetch_ics(SECRET_URL)
    assert SECRET_TOKEN not in str(exc_info.value)
    assert "ade.univ-smb.fr" not in str(exc_info.value)

    def raise_url_error(req: object, timeout: int = 30) -> object:
        raise urllib.error.URLError(f"timeout reaching {SECRET_URL}")

    monkeypatch.setattr(urllib.request, "urlopen", raise_url_error)
    with pytest.raises(ical_sync.IcalSyncError) as exc_info2:
        ical_sync.fetch_ics(SECRET_URL)
    assert SECRET_TOKEN not in str(exc_info2.value)


def test_snapshot_saved_only_on_content_change_and_history_preserved(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    links = _write_links(tmp_path, {"IDU": SECRET_URL})
    snapshots_dir = tmp_path / "snapshots"
    timestamps = iter(
        [
            datetime(2026, 12, 10, 3, 0, tzinfo=UTC),
            datetime(2026, 12, 12, 3, 0, tzinfo=UTC),
        ]
    )
    payloads = iter([ICS_V1, ICS_V1_NEW_DTSTAMP, ICS_V2])

    r1 = ical_sync.sync_all(
        links, snapshots_dir, fetch_fn=lambda _: next(payloads), now_fn=lambda: next(timestamps)
    )
    assert r1.results[0].status == "updated"

    r2 = ical_sync.sync_all(
        links, snapshots_dir, fetch_fn=lambda _: next(payloads), now_fn=lambda: next(timestamps)
    )
    assert r2.results[0].status == "unchanged"

    r3 = ical_sync.sync_all(
        links, snapshots_dir, fetch_fn=lambda _: next(payloads), now_fn=lambda: next(timestamps)
    )
    assert r3.results[0].status == "updated"

    idu_dirs = sorted(p.name for p in (snapshots_dir / "IDU").iterdir() if p.is_dir())
    assert idu_dirs == ["2026-12-10T030000Z", "2026-12-12T030000Z"]

    # Aucun secret dans les logs ni dans les fichiers générés
    assert SECRET_TOKEN not in caplog.text
    assert SECRET_URL not in caplog.text
    for json_file in (snapshots_dir / "IDU").rglob("*.json"):
        content = json_file.read_text(encoding="utf-8")
        assert SECRET_TOKEN not in content
        assert SECRET_URL not in content


def test_dead_or_empty_link_preserves_previous_snapshot_and_alerts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    links = _write_links(tmp_path, {"IDU": SECRET_URL})
    snapshots_dir = tmp_path / "snapshots"
    alert_url = "https://alerts.example.invalid/webhook?token=alert-secret"
    sent_alerts: list[str] = []

    class _DummyResponse:
        def __enter__(self) -> _DummyResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def fake_urlopen(req: urllib.request.Request, timeout: int = 30) -> _DummyResponse:
        assert req.full_url == alert_url
        assert isinstance(req.data, bytes)
        parsed = urllib.parse.parse_qs(req.data.decode("utf-8"))
        sent_alerts.append(parsed["message"][0])
        return _DummyResponse()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    # Jour 1 : succès
    t1 = datetime(2026, 12, 10, 3, 0, tzinfo=UTC)
    ical_sync.sync_all(links, snapshots_dir, fetch_fn=lambda _: ICS_V1, now_fn=lambda: t1)
    latest_before = (snapshots_dir / "IDU" / "latest.json").read_text(encoding="utf-8")

    # Jour 2 : calendrier vide (0 VEVENT)
    report_empty = ical_sync.sync_all(
        links, snapshots_dir, alert_url=alert_url, fetch_fn=lambda _: ICS_EMPTY_CAL
    )
    assert report_empty.has_errors
    assert report_empty.alert_sent is True
    assert (snapshots_dir / "IDU" / "latest.json").read_text(encoding="utf-8") == latest_before

    # Jour 3 : lien mort (IcalSyncError contenant l'URL)
    def fail_fetch(url: str) -> bytes:
        raise ical_sync.IcalSyncError(f"Impossible de joindre {url}")

    report_dead = ical_sync.sync_all(links, snapshots_dir, alert_url=alert_url, fetch_fn=fail_fetch)
    assert report_dead.has_errors
    assert report_dead.alert_sent is True
    assert (snapshots_dir / "IDU" / "latest.json").read_text(encoding="utf-8") == latest_before

    assert len(sent_alerts) == 2
    for alert_msg in sent_alerts:
        assert "IDU" in alert_msg
        assert SECRET_TOKEN not in alert_msg
        assert SECRET_URL not in alert_msg
    assert "alert-secret" not in caplog.text


def test_load_links_file_validates_format(tmp_path: Path) -> None:
    bad_file = tmp_path / "bad.json"
    bad_file.write_text('{"IDU": "ftp://invalid"}', encoding="utf-8")
    with pytest.raises(ical_sync.IcalSyncError):
        ical_sync.load_links_file(bad_file)


def test_check_health_reflects_state(tmp_path: Path) -> None:
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    assert ical_daemon.check_health(state_dir, enabled=False) == 0
    assert ical_daemon.check_health(state_dir, enabled=True) == 1

    (state_dir / "last_success").write_text(str(int(time.time())), encoding="utf-8")
    assert ical_daemon.check_health(state_dir, enabled=True) == 0

    (state_dir / "last_error").write_text("12345 erreur", encoding="utf-8")
    assert ical_daemon.check_health(state_dir, enabled=True) == 1


def test_cli_ical_sync_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    links = _write_links(tmp_path, {"IDU": SECRET_URL})
    snapshots_dir = tmp_path / "snapshots"
    monkeypatch.setattr(ical_sync, "fetch_ics", lambda _: ICS_V1)
    result = CliRunner().invoke(
        cli, ["ical-sync", "--links-file", str(links), "--snapshots-dir", str(snapshots_dir)]
    )
    assert result.exit_code == 0
    assert "IDU : nouvel instantané (1 événements)" in result.output
    assert SECRET_TOKEN not in result.output
