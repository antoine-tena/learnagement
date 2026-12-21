"""Séances déplacées, disparues, partagées entre agendas, changement d'heure (T-110)."""

from collections.abc import Iterator
from typing import Any

import pytest
from sqlalchemy import Engine

import domains.import_ade.routes as routes
from app import app
from tests.ade_helpers import (
    ADMIN,
    SESSIONS_URL,
    UNRECOGNIZED_URL,
    ade_database,
    ade_event,
    client_for,
    dump,
    rows,
    snapshot,
)

LATER = "2026-10-05T02:00:00+00:00"
CANCELLED_UIDS = "SELECT ical_uid FROM EXT_seance_planned WHERE cancelled_at IS NOT NULL"


@pytest.fixture()
def engine(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    with ade_database() as (database, connect):
        monkeypatch.setattr(routes, "get_connection", connect)
        yield database
    app.dependency_overrides.clear()


def _send(payload: dict[str, Any]) -> dict[str, Any]:
    response = client_for(ADMIN).post(SESSIONS_URL, json=payload)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


def test_moved_session_keeps_its_old_date(engine: Engine) -> None:
    _send(snapshot(ade_event("a")))
    moved = ade_event("a", start="2026-11-12T13:00:00+00:00", end="2026-11-12T14:30:00+00:00")

    result = _send(snapshot(moved, at=LATER))

    assert (result["updated"], result["moved"], result["created"]) == (1, 1, 0)
    assert rows(
        engine,
        "SELECT previous_date, previous_end_date, moved_at FROM EXT_seance_planned_move",
    ) == [("2026-11-10 08:00:00", "2026-11-10 09:30:00", "2026-10-05 02:00:00")]
    assert rows(engine, "SELECT date FROM EXT_seance_planned") == [("2026-11-12 13:00:00",)]


def test_missing_session_is_cancelled_not_deleted(engine: Engine) -> None:
    _send(snapshot(ade_event("a"), ade_event("b")))

    result = _send(snapshot(ade_event("a"), at=LATER))

    assert result["cancelled"] == 1
    assert rows(engine, CANCELLED_UIDS) == [("b",)]
    assert len(rows(engine, "SELECT ical_uid FROM EXT_seance_planned")) == 2


def test_cancelled_session_comes_back(engine: Engine) -> None:
    _send(snapshot(ade_event("a"), ade_event("b")))
    _send(snapshot(ade_event("a"), at=LATER))

    _send(snapshot(ade_event("a"), ade_event("b"), at="2026-10-06T02:00:00+00:00"))

    assert rows(engine, CANCELLED_UIDS) == []


def test_past_session_the_agenda_no_longer_shows_stays(engine: Engine) -> None:
    past = ade_event("past", start="2026-09-15T08:00:00+00:00", end="2026-09-15T10:00:00+00:00")
    _send(snapshot(past, ade_event("a"), at="2026-09-10T02:00:00+00:00"))

    result = _send(snapshot(ade_event("a"), at=LATER))

    assert result["cancelled"] == 0
    assert rows(engine, CANCELLED_UIDS) == []


def _many(count: int) -> list[dict[str, Any]]:
    return [ade_event(f"s{number:02}") for number in range(count)]


def test_truncated_agenda_cancels_nothing_unless_confirmed(engine: Engine) -> None:
    _send(snapshot(*_many(30)))

    held = _send(snapshot(*_many(5), at=LATER))

    assert (held["cancelled"], held["cancellations_held"]) == (0, 25)
    assert rows(engine, CANCELLED_UIDS) == []

    confirmed = _send(snapshot(*_many(5), at=LATER, allow_mass_cancellation=True))

    assert (confirmed["cancelled"], confirmed["cancellations_held"]) == (25, 0)


def test_older_snapshot_is_refused(engine: Engine) -> None:
    _send(snapshot(ade_event("a"), at=LATER))
    before = dump(engine)

    response = client_for(ADMIN).post(SESSIONS_URL, json=snapshot(ade_event("b")))

    assert response.status_code == 409
    assert dump(engine) == before


def test_shared_session_is_cancelled_once_no_agenda_has_it(engine: Engine) -> None:
    _send(snapshot(ade_event("shared"), ade_event("own")))
    _send(snapshot(ade_event("shared"), calendar="SNI"))

    first = _send(snapshot(ade_event("own"), at=LATER))

    assert first["cancelled"] == 0
    assert rows(engine, CANCELLED_UIDS) == []

    second = _send(snapshot(ade_event("other"), calendar="SNI", at=LATER))

    assert second["cancelled"] == 1
    assert rows(engine, CANCELLED_UIDS) == [("shared",)]


def test_older_agenda_does_not_undo_a_newer_move(engine: Engine) -> None:
    _send(snapshot(ade_event("shared")))
    moved = ade_event("shared", start="2026-11-12T13:00:00+00:00", end="2026-11-12T14:30:00+00:00")
    _send(snapshot(moved, at=LATER))

    result = _send(snapshot(ade_event("shared"), calendar="SNI"))

    assert result["unchanged"] == 1
    assert rows(engine, "SELECT date FROM EXT_seance_planned") == [("2026-11-12 13:00:00",)]


@pytest.mark.parametrize(
    ("start", "day"),
    [
        # Heure d'été (UTC+2) : 00 h 30 à Paris est encore la veille en UTC.
        ("2026-10-24T22:30:00+00:00", "2026-10-25"),
        # Heure d'hiver (UTC+1), après le changement du 25 octobre 2026.
        ("2026-10-25T23:30:00+00:00", "2026-10-26"),
        ("2027-03-28T22:30:00+00:00", "2027-03-29"),
    ],
)
def test_day_is_computed_in_paris_across_time_changes(engine: Engine, start: str, day: str) -> None:
    end = start.replace(":30:00", ":45:00")
    _send(snapshot(ade_event("night", start=start, end=end, summary="Réunion", lines=())))

    listed = client_for(ADMIN).get(UNRECOGNIZED_URL).json()["sessions"][0]

    assert listed["day"] == day
    assert listed["start"] == start.replace("+00:00", "Z")


def test_weekly_session_across_the_time_change_is_stored_in_utc(engine: Engine) -> None:
    summer = ade_event("w1", start="2026-10-19T08:00:00+02:00", end="2026-10-19T10:00:00+02:00")
    winter = ade_event("w2", start="2026-10-26T08:00:00+01:00", end="2026-10-26T10:00:00+01:00")
    _send(snapshot(summer, winter))

    result = _send(snapshot(summer, winter))

    assert result["moved"] == 0
    assert rows(engine, "SELECT date, end_date FROM EXT_seance_planned ORDER BY date") == [
        ("2026-10-19 06:00:00", "2026-10-19 08:00:00"),
        ("2026-10-26 07:00:00", "2026-10-26 09:00:00"),
    ]
