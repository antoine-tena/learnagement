"""L'envoi des instantanés d'ADE à l'API (learnagement#T-110)."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from click.testing import CliRunner

from learnagement_scraping import ade_import, api_client, ical_sync
from learnagement_scraping.cli import cli

CAPTURED_AT = datetime(2026, 10, 1, 2, tzinfo=UTC)
ICS = (
    "BEGIN:VCALENDAR\r\n"
    "BEGIN:VEVENT\r\n"
    "UID:ADE60-fictif-1\r\n"
    "DTSTART:20261110T080000Z\r\n"
    "DTEND:20261110T093000Z\r\n"
    "SUMMARY:INFO732 Bases de données (CM)\r\n"
    "DESCRIPTION:INFO732 Bases de données (CM)\\nFICTIF CAMILLE\\nIDU-4-Promo\r\n"
    "END:VEVENT\r\n"
    "END:VCALENDAR\r\n"
).encode()
COUNTS = {
    "imported": 1,
    "created": 1,
    "updated": 0,
    "unchanged": 0,
    "moved": 0,
    "cancelled": 0,
    "cancellations_held": 0,
    "unrecognized_sessions": 0,
}


def _snapshots(tmp_path: Path, filiere: str = "IDU") -> Path:
    folder = tmp_path / "snapshots"
    result = ical_sync.sync_filiere(
        filiere, "https://ade.invalid", folder, fetch_fn=lambda _: ICS, now_fn=lambda: CAPTURED_AT
    )
    assert result.status == "updated"
    return folder


def _fake_api(
    monkeypatch: pytest.MonkeyPatch, status: int, body: object
) -> list[tuple[str, dict[str, object]]]:
    calls: list[tuple[str, dict[str, object]]] = []

    def transport(
        url: str, payload: dict[str, object], headers: dict[str, str], timeout: float
    ) -> tuple[int, str]:
        calls.append((url, payload))
        return status, json.dumps(body)

    client = api_client.ApiClient("http://api.invalid", "token", transport=transport)
    monkeypatch.setattr(api_client, "from_env", lambda: client)
    return calls


def test_snapshot_is_sent_as_the_api_expects(tmp_path: Path) -> None:
    [pointer] = ade_import.latest_pointers(_snapshots(tmp_path))

    assert ade_import.load_snapshot(pointer) == {
        "calendar": "IDU",
        "snapshot_at": "2026-10-01T02:00:00+00:00",
        "sessions": [
            {
                "uid": "ADE60-fictif-1",
                "summary": "INFO732 Bases de données (CM)",
                "description": "INFO732 Bases de données (CM)\nFICTIF CAMILLE\nIDU-4-Promo",
                "start": "2026-11-10T08:00:00+00:00",
                "end": "2026-11-10T09:30:00+00:00",
            }
        ],
    }


@pytest.mark.parametrize(
    "content",
    [
        "{",
        '{"meta": {"event_count": 0}, "events": []}',
        '{"meta": {"event_count": 2}, "events": [{}]}',
        '{"meta": {"event_count": 1}, "events": [{"uid": "a"}]}',
    ],
    ids=["unreadable", "empty", "partial", "missing-fields"],
)
def test_broken_snapshot_is_not_sent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    folder = _snapshots(tmp_path)
    next(folder.glob("IDU/*/edt.json")).write_text(content, encoding="utf-8")
    calls = _fake_api(monkeypatch, 200, COUNTS)

    result = CliRunner().invoke(cli, ["ade-import", "--snapshots-dir", str(folder)])

    assert result.exit_code == 1
    assert calls == []


def test_command_reports_the_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake_api(monkeypatch, 200, COUNTS)

    result = CliRunner().invoke(cli, ["ade-import", "--snapshots-dir", str(_snapshots(tmp_path))])

    assert result.exit_code == 0, result.output
    assert "IDU : 1 séances, 1 créées" in result.output
    [(url, payload)] = calls
    assert url == "http://api.invalid/import/ade/sessions"
    assert payload["allow_mass_cancellation"] is False


def test_refusal_never_prints_what_was_sent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    detail = [{"loc": ["body", "sessions", 0], "msg": "refusé", "input": "FICTIF CAMILLE"}]
    _fake_api(monkeypatch, 422, {"detail": detail})

    result = CliRunner().invoke(cli, ["ade-import", "--snapshots-dir", str(_snapshots(tmp_path))])

    assert result.exit_code == 1
    assert "body.sessions.0 : refusé" in result.output
    assert "FICTIF" not in result.output
