"""Une base SQLite et un agenda fictifs pour les tests de l'import d'ADE."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.pool import StaticPool

import domains.import_ade.routes as routes
from api.dependencies import get_current_active_user
from app import app
from models.user import User

SESSIONS_URL = "/import/ade/sessions"
UNRECOGNIZED_URL = "/import/ade/unrecognized"
CAPTURED_AT = "2026-10-01T02:00:00+00:00"
# L'heure du serveur pendant les tests : les séances fictives restent récentes.
NOW = datetime(2026, 10, 6, 12, tzinfo=UTC)

ADMIN = User(
    id=301,
    prenom="David",
    nom="Admin",
    ExplicitSecondaryK="david.admin",
    main_role="administratif",
    roles=["connected_user", "administratif"],
)

SCHEMA = """
CREATE TABLE MAQUETTE_module (id_module INTEGER PRIMARY KEY, code_module TEXT);
CREATE TABLE LNM_seance_type (id_seance_type INTEGER PRIMARY KEY, type TEXT);
CREATE TABLE LNM_groupe (id_groupe INTEGER PRIMARY KEY, nom_groupe TEXT);
CREATE TABLE LNM_enseignant (id_enseignant INTEGER PRIMARY KEY, nom TEXT, prenom TEXT);
CREATE TABLE EXT_seance_planned (
    id_seance_planned INTEGER PRIMARY KEY AUTOINCREMENT, ical_uid TEXT UNIQUE NOT NULL,
    date TEXT NOT NULL, end_date TEXT NOT NULL, id_module INTEGER, id_seance_type INTEGER,
    summary TEXT NOT NULL, snapshot_at TEXT NOT NULL, cancelled_at TEXT
);
CREATE TABLE EXT_seance_planned_as_calendar (
    id_seance_planned INTEGER, calendar TEXT, PRIMARY KEY (id_seance_planned, calendar)
);
CREATE TABLE EXT_seance_planned_as_groupe (id_seance_planned INTEGER, id_groupe INTEGER);
CREATE TABLE EXT_seance_planned_as_enseignant (id_seance_planned INTEGER, id_enseignant INTEGER);
CREATE TABLE EXT_seance_planned_erased_enseignant (
    id_seance_planned INTEGER, id_enseignant INTEGER
);
CREATE TABLE EXT_seance_planned_move (
    id_seance_planned_move INTEGER PRIMARY KEY AUTOINCREMENT, id_seance_planned INTEGER,
    previous_date TEXT, previous_end_date TEXT, moved_at TEXT
);
CREATE TABLE EXT_seance_planned_unrecognized (
    id_seance_planned INTEGER, line_number INTEGER, element TEXT, raw_text TEXT, reason TEXT
);
CREATE TABLE EXT_calendar_import (calendar TEXT PRIMARY KEY, snapshot_at TEXT NOT NULL);
INSERT INTO MAQUETTE_module VALUES (1, 'INFO732_IDU'), (2, 'MATH501');
INSERT INTO LNM_seance_type VALUES (1, 'CM'), (2, 'TD'), (3, 'TP'), (4, 'Exam');
INSERT INTO LNM_groupe VALUES (10, 'IDU4'), (11, 'IDU4_TD1'), (12, 'IDU4_TP11');
INSERT INTO LNM_enseignant VALUES (20, 'Fictif', 'Camille'), (21, 'Imaginé', 'Léa');
"""


def ade_event(
    uid: str,
    start: str = "2026-11-10T08:00:00+00:00",
    end: str = "2026-11-10T09:30:00+00:00",
    summary: str = "INFO732 Bases de données (CM)",
    lines: tuple[str, ...] = ("FICTIF CAMILLE", "IDU-4-Promo"),
    exported: str = "01/10/2026 04:00",
) -> dict[str, Any]:
    description = "\n".join([summary, *lines, f"(Exporté le: {exported}),Bases de données"])
    return {
        "uid": uid,
        "summary": summary,
        "description": description,
        "start": start,
        "end": end,
    }


def snapshot(
    *sessions: dict[str, Any],
    calendar: str = "IDU",
    at: str = CAPTURED_AT,
    **options: Any,  # noqa: ANN401
) -> dict[str, Any]:
    return {"calendar": calendar, "snapshot_at": at, "sessions": list(sessions), **options}


@contextmanager
def ade_database() -> Iterator[tuple[Engine, Any]]:
    """Le moteur SQLite et la fonction qui remplace `get_connection`."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    raw = engine.raw_connection()
    try:
        raw.executescript(SCHEMA)
        raw.commit()
    finally:
        raw.close()

    @contextmanager
    def connect() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    try:
        yield engine, connect
    finally:
        engine.dispose()


def patch_api(monkeypatch: pytest.MonkeyPatch, connect: Any, now: datetime = NOW) -> None:  # noqa: ANN401
    """Branche les routes sur la base fictive, à l'heure donnée."""
    monkeypatch.setattr(routes, "get_connection", connect)
    monkeypatch.setattr(routes, "campus_now", lambda: now)


def client_for(user: User | None) -> TestClient:
    app.dependency_overrides.clear()
    if user is not None:
        app.dependency_overrides[get_current_active_user] = lambda: user
    return TestClient(app)


def rows(engine: Engine, sql: str) -> list[tuple[Any, ...]]:
    with engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(sql))]


def dump(engine: Engine) -> dict[str, list[tuple[Any, ...]]]:
    """Tout ce que l'import écrit, pour comparer deux passages."""
    tables = (
        "EXT_seance_planned",
        "EXT_seance_planned_as_calendar",
        "EXT_seance_planned_as_groupe",
        "EXT_seance_planned_as_enseignant",
        "EXT_seance_planned_erased_enseignant",
        "EXT_seance_planned_move",
        "EXT_seance_planned_unrecognized",
        "EXT_calendar_import",
    )
    return {table: rows(engine, f"SELECT * FROM {table} ORDER BY 1, 2") for table in tables}
