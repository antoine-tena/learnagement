"""Ce que l'import oublie : vieux textes non reconnus, liens effacés à la demande (T-110)."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import Engine, text

from app import app
from tests.ade_helpers import (
    ADMIN,
    NOW,
    SESSIONS_URL,
    UNRECOGNIZED_URL,
    ade_database,
    ade_event,
    client_for,
    dump,
    patch_api,
    rows,
    snapshot,
)

MONTHS_LATER = datetime(2026, 12, 22, 12, tzinfo=UTC)
TEXTS_SQL = "SELECT element, raw_text, reason FROM EXT_seance_planned_unrecognized"
LINKS_SQL = "SELECT id_enseignant FROM EXT_seance_planned_as_enseignant ORDER BY 1"

type Clock = Callable[[datetime], None]


@pytest.fixture()
def database(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[Engine, Clock]]:
    with ade_database() as (engine, connect):
        patch_api(monkeypatch, connect)
        yield engine, lambda now: patch_api(monkeypatch, connect, now)
    app.dependency_overrides.clear()


def _old_event() -> dict[str, Any]:
    return ade_event(
        "old",
        start="2026-10-02T08:00:00+00:00",
        end="2026-10-02T10:00:00+00:00",
        lines=("INCONNU Dominique",),
    )


def _send(payload: dict[str, Any]) -> dict[str, Any]:
    response = client_for(ADMIN).post(SESSIONS_URL, json=payload)
    assert response.status_code == 200, response.text
    summary: dict[str, Any] = response.json()
    return summary


def test_any_import_erases_the_text_of_old_sessions(database: tuple[Engine, Clock]) -> None:
    engine, at_time = database
    _send(snapshot(_old_event()))
    assert rows(engine, TEXTS_SQL) == [("teacher", "INCONNU Dominique", "unknown_teacher")]

    at_time(MONTHS_LATER)
    _send(snapshot(ade_event("other"), calendar="SCEM"))

    assert rows(engine, TEXTS_SQL) == [("teacher", "", "unknown_teacher")]
    report = client_for(ADMIN).get(UNRECOGNIZED_URL).json()
    assert report["counts"] == {"teacher": 1}


@pytest.mark.parametrize(
    "first_import_at", [NOW, MONTHS_LATER], ids=["erased-later", "already-old"]
)
def test_next_pass_neither_rewrites_nor_counts_a_change(
    database: tuple[Engine, Clock], first_import_at: datetime
) -> None:
    engine, at_time = database
    at_time(first_import_at)
    _send(snapshot(_old_event()))
    at_time(MONTHS_LATER)
    _send(snapshot(_old_event()))
    before = dump(engine)

    result = _send(snapshot(_old_event()))

    assert (result["updated"], result["unchanged"], result["moved"]) == (0, 1, 0)
    assert dump(engine) == before
    assert rows(engine, TEXTS_SQL) == [("teacher", "", "unknown_teacher")]


@pytest.mark.parametrize(
    ("age", "kept"),
    [(timedelta(days=30, minutes=-1), "INCONNU Dominique"), (timedelta(days=30, minutes=1), "")],
)
def test_text_is_kept_thirty_days_after_the_end(
    database: tuple[Engine, Clock], age: timedelta, kept: str
) -> None:
    engine, at_time = database
    at_time(datetime(2026, 10, 2, 10, tzinfo=UTC) + age)

    _send(snapshot(_old_event()))

    assert rows(engine, "SELECT raw_text FROM EXT_seance_planned_unrecognized") == [(kept,)]


def _erase(engine: Engine, teacher_id: int) -> None:
    """Ce qu'écrit la commande `erase-teacher-data` du lanceur."""
    with engine.begin() as conn:
        for sql in (
            "INSERT INTO EXT_seance_planned_erased_enseignant "
            "SELECT id_seance_planned, :id FROM EXT_seance_planned",
            "DELETE FROM EXT_seance_planned_as_enseignant WHERE id_enseignant = :id",
            "DELETE FROM EXT_seance_planned_unrecognized WHERE raw_text LIKE '%Camille%' "
            "AND :id = 20",
        ):
            conn.execute(text(sql), {"id": teacher_id})


def test_erased_session_is_not_linked_to_that_teacher_again(
    database: tuple[Engine, Clock],
) -> None:
    engine, _ = database
    lines = ("FICTIF CAMILLE", "IMAGINÉ Léa", "FICTIF Camille remplaçant")
    _send(snapshot(ade_event("a", lines=lines)))
    _erase(engine, 20)
    before = dump(engine)

    result = _send(snapshot(ade_event("a", lines=lines)))

    assert (result["updated"], result["unchanged"]) == (0, 1)
    assert result["unrecognized_sessions"] == 0
    assert dump(engine) == before
    assert rows(engine, LINKS_SQL) == [(21,)]


def test_namesakes_of_an_erased_teacher(database: tuple[Engine, Clock]) -> None:
    """Un homonyme exact rend la ligne ambiguë ; le seul nom de famille commun ne change rien."""
    engine, _ = database
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant VALUES (22, 'Fictif', 'Camille'), (23, 'Fictif', 'Sam')"
            )
        )
    lines = ("FICTIF CAMILLE", "FICTIF SAM")
    _send(snapshot(ade_event("a", lines=lines)))
    _erase(engine, 20)

    result = _send(snapshot(ade_event("a", lines=lines)))

    assert result["unrecognized_sessions"] == 0
    assert rows(engine, TEXTS_SQL) == []
    assert rows(engine, LINKS_SQL) == [(23,)]


def test_a_session_published_after_the_erasure_is_linked(database: tuple[Engine, Clock]) -> None:
    engine, _ = database
    _send(snapshot(ade_event("a")))
    _erase(engine, 20)

    _send(snapshot(ade_event("a"), ade_event("b")))

    assert rows(engine, LINKS_SQL) == [(20,)]
