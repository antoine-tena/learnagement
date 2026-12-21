"""Base SQLite aux tables de la mobilité, avec un jeu fixe, pour les tests de bout en bout."""

import re
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, event, text

import api.dependencies as api_dependencies
import db.connection as db_connection
import domains.lnm_mobility_assignment as assignment_package
from api.dependencies import Rows, get_current_active_user
from app import app
from models.request import SQLRequest
from models.user import User

# SQLite ne connaît pas l'upsert MySQL ; le jeu n'a aucune ligne à mettre à jour.
MYSQL_UPSERT_PATTERN = re.compile(r"ON DUPLICATE KEY UPDATE.*", re.DOTALL)

MOBILITY_SCHEMA = """
CREATE TABLE LNM_promo (id_promo INTEGER PRIMARY KEY, id_filiere INTEGER, annee INTEGER);
CREATE TABLE LNM_etudiant (
    id_etudiant INTEGER PRIMARY KEY, id_promo INTEGER, mobility_z_score REAL
);
CREATE TABLE MOB_partner_university (
    id_partner_university INTEGER PRIMARY KEY, type TEXT,
    S8_total_places INTEGER, S9_total_places INTEGER
);
CREATE TABLE MOB_partner_university_places (
    id_partner_university INTEGER, id_filiere INTEGER, annee INTEGER, number_of_places INTEGER
);
CREATE TABLE MOB_filiere_quota (
    id_filiere INTEGER, annee_scolaire TEXT, id_semestre INTEGER, places INTEGER
);
CREATE TABLE MOB_wish (
    id_wish INTEGER PRIMARY KEY AUTOINCREMENT, id_etudiant INTEGER,
    id_partner_university INTEGER, id_semestre INTEGER, priority INTEGER, submission_date TEXT
);
CREATE TABLE MOB_assignment (
    id_assignment INTEGER PRIMARY KEY AUTOINCREMENT, id_etudiant INTEGER UNIQUE,
    id_partner_university INTEGER, id_semestre INTEGER, status TEXT
);
CREATE TABLE MOB_assignment_run (
    id_assignment_run INTEGER PRIMARY KEY AUTOINCREMENT, requested_by INTEGER, parameters TEXT,
    state TEXT, running_lock INTEGER UNIQUE, progress INTEGER NOT NULL DEFAULT 0, step TEXT,
    eligible_count INTEGER, assigned_count INTEGER, error_code TEXT, started_at TEXT,
    heartbeat_at TEXT, finished_at TEXT
);
CREATE TABLE MOB_campaign (
    id_campaign INTEGER PRIMARY KEY, wishes_closed_at TEXT, wishes_closed_by INTEGER
);
INSERT INTO MOB_campaign VALUES (1, NULL, NULL)
"""

# Promo 1 : 4A filière 1 ; promo 2 : 4A filière 2 ; promo 3 : 5A.
# Étudiant 6 : vœux non soumis ; 7 : sans Z-score ; 8 : 5A.
MOBILITY_DATASET = """
INSERT INTO LNM_promo VALUES (1, 1, 4), (2, 2, 4), (3, 1, 5);
INSERT INTO LNM_etudiant VALUES
    (1, 1, 2.0), (2, 1, 1.0), (3, 1, 1.0), (4, 2, 0.5), (5, 2, 0.0),
    (6, 1, 3.0), (7, 1, NULL), (8, 3, 3.0);
INSERT INTO MOB_partner_university VALUES
    (10, 'ERASMUS', 1, 1), (20, 'ERASMUS', 3, 0), (30, 'stage', NULL, NULL);
INSERT INTO MOB_partner_university_places VALUES
    (10, 1, 4, 2), (10, 2, 5, 1), (20, 1, 4, 1), (20, 2, 4, 2);
INSERT INTO MOB_filiere_quota VALUES
    (1, '2026-2027', 8, 5), (2, '2026-2027', 8, 1), (2, '2026-2027', 9, 0);
INSERT INTO MOB_wish
    (id_etudiant, id_partner_university, id_semestre, priority, submission_date) VALUES
    (1, 10, 8, 1, '2026-11-01'),
    (2, 10, 8, 1, '2026-11-02'), (2, 20, 8, 2, '2026-11-02'), (2, 30, 9, 3, '2026-11-02'),
    (3, 20, 8, 1, '2026-11-01'),
    (4, 10, 9, 1, '2026-11-01'), (4, 20, 8, 2, '2026-11-01'),
    (5, 20, 8, 1, '2026-11-01'),
    (6, 10, 8, 1, NULL),
    (7, 10, 8, 1, '2026-11-01'),
    (8, 10, 8, 1, '2026-11-01');
INSERT INTO MOB_assignment (id_etudiant, id_partner_university, id_semestre, status) VALUES
    (5, 10, 8, 'pending'), (8, 10, 8, 'accepted')
"""

RI_USER = User(
    id=900,
    prenom="Rita",
    nom="International",
    ExplicitSecondaryK="rita.international",
    main_role="administratif",
    roles=["connected_user", "administratif", "relations_internationales"],
    responsibilities=[],
)


def student_user(id_etudiant: int) -> User:
    return User(
        id=id_etudiant,
        prenom="Etu",
        nom="Fictif",
        ExplicitSecondaryK=f"etu.{id_etudiant}",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        responsibilities=[],
    )


def client_as(monkeypatch: pytest.MonkeyPatch, user: User) -> TestClient:
    """Client HTTP de l'API, connecté comme `user`."""
    monkeypatch.setitem(app.dependency_overrides, get_current_active_user, lambda: user)
    return TestClient(app, raise_server_exceptions=False)


def _register_mysql_functions(dbapi_conn: sqlite3.Connection, _record: object) -> None:
    dbapi_conn.create_function("NOW", 0, lambda: "2026-12-10 12:00:00")


def run_script(engine: Engine, script: str) -> None:
    with engine.begin() as conn:
        for statement in script.split(";"):
            conn.execute(text(statement))


def read_rows(engine: Engine, sql: str) -> list[tuple[object, ...]]:
    with engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(sql))]


def load_mobility_database(monkeypatch: pytest.MonkeyPatch, directory: Path) -> Engine:
    """Branche l'API sur une base neuve dans `directory`, remplie du jeu fixe."""
    engine = use_sqlite(monkeypatch, sqlite_url(directory))
    run_script(engine, MOBILITY_SCHEMA)
    run_script(engine, MOBILITY_DATASET)
    return engine


def sqlite_url(directory: Path) -> str:
    return f"sqlite:///{directory}/mobility.db"


def use_sqlite(monkeypatch: pytest.MonkeyPatch, url: str) -> Engine:
    """Branche l'API sur la base SQLite `url`, comme le ferait une base du lanceur."""
    engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    event.listen(engine, "connect", _register_mysql_functions)
    monkeypatch.setattr(db_connection, "_engine", engine)
    for module in (db_connection, api_dependencies, assignment_package):
        monkeypatch.setattr(module, "get_connection", db_connection.get_connection)
    real_db_request = assignment_package.db_request

    def sqlite_db_request(
        user: User | None, request: SQLRequest, conn: Connection | None = None
    ) -> Rows:
        request.request = MYSQL_UPSERT_PATTERN.sub("", request.request)
        return real_db_request(user, request, conn=conn)

    monkeypatch.setattr(assignment_package, "db_request", sqlite_db_request)
    return engine
