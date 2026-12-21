"""Tests des cas limites de la synchronisation ADE iCal (secrets, absence de fichier, erreurs)."""

from __future__ import annotations

import http.client
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
from click.testing import CliRunner

from learnagement_scraping import ical_daemon, ical_sync
from learnagement_scraping.cli import cli

SECRET_TOKEN = "super-secret-ade-token-987654"
SECRET_URL = (
    "https://ade.univ-smb.fr/jsp/custom/modules/plannings/anonymous_cal.jsp"
    f"?token={SECRET_TOKEN}&projectId=1"
)
ALERT_URL = "https://alerts.example.invalid/webhook?token=alert-secret-123"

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


class _DummyResponse:
    def __init__(self, payload: bytes = b"") -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> _DummyResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_redact_secrets_masks_standalone_secret_param_value() -> None:
    msg = f"HTTP 403 Jeton invalide {SECRET_TOKEN} pour projectId 1"
    redacted = ical_sync.redact_secrets(msg, [SECRET_URL])
    assert SECRET_TOKEN not in redacted
    assert "[REDACTED]" in redacted
    assert "projectId 1" in redacted


def test_fetch_ics_handles_http_exception_and_empty_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_incomplete(req: object, timeout: int = 30) -> object:
        raise http.client.BadStatusLine(f"bad response for {SECRET_TOKEN} {SECRET_URL}")

    monkeypatch.setattr(urllib.request, "urlopen", raise_incomplete)
    with pytest.raises(ical_sync.IcalSyncError) as exc_info:
        ical_sync.fetch_ics(SECRET_URL)
    assert SECRET_TOKEN not in str(exc_info.value)
    assert "ade.univ-smb.fr" not in str(exc_info.value)

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=30: _DummyResponse(b"   \n"))
    with pytest.raises(ical_sync.IcalSyncError, match="Réponse vide"):
        ical_sync.fetch_ics(SECRET_URL)


def test_load_links_file_missing_dir_empty_and_bad_encoding(tmp_path: Path) -> None:
    missing = tmp_path / "ade_ical_links.json"
    with pytest.raises(ical_sync.IcalSyncError, match="absent"):
        ical_sync.load_links_file(missing)

    dir_path = tmp_path / "mounted_dir.json"
    dir_path.mkdir()
    with pytest.raises(ical_sync.IcalSyncError, match="dossier"):
        ical_sync.load_links_file(dir_path)

    empty_file = tmp_path / "empty.json"
    empty_file.write_text("   \n", encoding="utf-8")
    with pytest.raises(ical_sync.IcalSyncError, match="vide"):
        ical_sync.load_links_file(empty_file)

    bad_utf8 = tmp_path / "bad_utf8.json"
    bad_utf8.write_bytes(b"\xff\xfe" + SECRET_TOKEN.encode("utf-8"))
    with pytest.raises(ical_sync.IcalSyncError, match="UTF-8") as exc_info:
        ical_sync.load_links_file(bad_utf8)
    assert SECRET_TOKEN not in str(exc_info.value)


def test_load_links_file_never_leaks_invalid_url(tmp_path: Path) -> None:
    bad_url_file = tmp_path / "bad_url.json"
    bad_url = f"ftp://ade.univ-smb.fr/cal?token={SECRET_TOKEN}"
    bad_url_file.write_text(json.dumps({"IDU": bad_url}), encoding="utf-8")
    with pytest.raises(ical_sync.IcalSyncError) as exc_info:
        ical_sync.load_links_file(bad_url_file)
    assert SECRET_TOKEN not in str(exc_info.value)
    assert "ftp://" not in str(exc_info.value)


def test_send_alert_handles_generator_secrets_and_redacts_warning(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING)
    assert ical_sync.send_alert("", "message") is False

    def fail_alert(req: object, timeout: int = 30) -> object:
        raise urllib.error.URLError(f"down {ALERT_URL} ref {SECRET_TOKEN}")

    monkeypatch.setattr(urllib.request, "urlopen", fail_alert)
    ok = ical_sync.send_alert(
        ALERT_URL,
        f"échec {SECRET_TOKEN}",
        secrets=(s for s in [SECRET_URL]),
    )
    assert ok is False
    assert SECRET_TOKEN not in caplog.text
    assert "alert-secret-123" not in caplog.text
    assert "alerts.example.invalid" not in caplog.text


def test_daemon_missing_links_preserves_snapshots_and_sets_unhealthy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    snapshots_dir = tmp_path / "snapshots"
    state_dir = tmp_path / "state"
    links_file = tmp_path / "ade_ical_links.json"
    links_file.write_text(json.dumps({"IDU": SECRET_URL}), encoding="utf-8")

    # Jour 1 : snapshot valide créé
    monkeypatch.setattr(ical_sync, "fetch_ics", lambda _: ICS_V1)
    assert ical_daemon._run_once_with_state(links_file, snapshots_dir, state_dir, "") == 0
    latest_before = (snapshots_dir / "IDU" / "latest.json").read_text(encoding="utf-8")
    assert ical_daemon.check_health(state_dir, enabled=True) == 0

    # Jour 2 : fichier des liens absent -> erreur + alerte + snapshots préservés
    sent_alerts: list[str] = []

    def fake_alert_post(req: urllib.request.Request, timeout: int = 30) -> _DummyResponse:
        assert isinstance(req.data, bytes)
        sent_alerts.append(urllib.parse.parse_qs(req.data.decode("utf-8"))["message"][0])
        return _DummyResponse()

    monkeypatch.setattr(urllib.request, "urlopen", fake_alert_post)
    links_file.unlink()
    rc = ical_daemon._run_once_with_state(links_file, snapshots_dir, state_dir, ALERT_URL)
    assert rc == 1
    assert (snapshots_dir / "IDU" / "latest.json").read_text(encoding="utf-8") == latest_before
    assert len(sent_alerts) == 1
    assert "absent" in sent_alerts[0]
    assert ical_daemon.check_health(state_dir, enabled=True) == 1
    assert ical_daemon.check_health(state_dir, enabled=False) == 0
    assert SECRET_TOKEN not in caplog.text
    assert "alert-secret-123" not in caplog.text


def test_sync_all_continues_other_filieres_when_one_fails(tmp_path: Path) -> None:
    links_file = tmp_path / "ade_ical_links.json"
    bad_url = f"https://ade.univ-smb.fr/dead?token={SECRET_TOKEN}"
    good_url = "https://ade.univ-smb.fr/good?token=good-secret-token"
    links_file.write_text(json.dumps({"BAD": bad_url, "GOOD": good_url}), encoding="utf-8")
    snapshots_dir = tmp_path / "snapshots"

    def fake_fetch(url: str) -> bytes:
        if url == bad_url:
            raise ical_sync.IcalSyncError(f"404 sur {url}")
        return ICS_V1

    report = ical_sync.sync_all(links_file, snapshots_dir, fetch_fn=fake_fetch)
    statuses = {r.filiere: r.status for r in report.results}
    assert statuses == {"BAD": "error", "GOOD": "updated"}
    assert report.has_errors is True
    assert (snapshots_dir / "GOOD" / "latest.json").is_file()
    assert not (snapshots_dir / "BAD" / "latest.json").exists()
    bad_result = next(r for r in report.results if r.filiere == "BAD")
    assert SECRET_TOKEN not in bad_result.error


def test_cli_ical_sync_missing_file_and_redacts_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = tmp_path / "ade_ical_links.json"
    result = CliRunner().invoke(
        cli, ["ical-sync", "--links-file", str(missing), "--snapshots-dir", str(tmp_path / "s")]
    )
    assert result.exit_code != 0
    assert "absent" in result.output

    def boom(*args: object, **kwargs: object) -> object:
        raise ical_sync.IcalSyncError(f"échec {SECRET_URL}")

    monkeypatch.setattr(ical_sync, "sync_all", boom)
    result2 = CliRunner().invoke(
        cli, ["ical-sync", "--links-file", str(missing), "--snapshots-dir", str(tmp_path / "s")]
    )
    assert result2.exit_code != 0
    assert SECRET_TOKEN not in result2.output
    assert "ade.univ-smb.fr" not in result2.output
    assert "[REDACTED]" in result2.output
