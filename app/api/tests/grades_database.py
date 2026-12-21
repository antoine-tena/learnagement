"""Une base SQLite de notes fictives, pour jouer les vraies requêtes des routes de notes."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from typing import cast

import pytest
from sqlalchemy import Connection, create_engine, event, text
from sqlalchemy.pool import StaticPool

import api.dependencies as api_dependencies

# Module 1 (responsable 7) : UE 1 ; module 2 (responsable 7) : UE 1. Étudiants 101 et 102.
SCHEMA = """
CREATE TABLE LNM_filiere (id_filiere INTEGER PRIMARY KEY, nom_filiere TEXT);
CREATE TABLE LNM_statut (id_statut INTEGER PRIMARY KEY, nom_statut TEXT);
CREATE TABLE LNM_promo (
    id_promo INTEGER PRIMARY KEY, id_filiere INTEGER, id_statut INTEGER, annee INTEGER
);
CREATE TABLE LNM_etudiant (
    id_etudiant INTEGER PRIMARY KEY, nom TEXT, prenom TEXT, id_promo INTEGER
);
CREATE TABLE MAQUETTE_module (
    id_module INTEGER PRIMARY KEY, code_module TEXT, nom TEXT, id_responsable INTEGER
);
CREATE TABLE MAQUETTE_learning_unit (
    id_learning_unit INTEGER PRIMARY KEY, id_promo INTEGER,
    learning_unit_code TEXT, learning_unit_name TEXT
);
CREATE TABLE MAQUETTE_module_as_learning_unit (id_module INTEGER, id_learning_unit INTEGER);
CREATE TABLE MAQUETTE_module_coefficient (
    id_module INTEGER, id_learning_unit INTEGER, coefficient NUMERIC
);
CREATE TABLE LNM_evaluation_type (id_evaluation_type INTEGER PRIMARY KEY, evaluation_name TEXT);
CREATE TABLE ETU_classical_evaluation (
    id_etudiant INTEGER, id_evaluation_type INTEGER, evaluation NUMERIC, date TEXT,
    id_module INTEGER, assessment_status TEXT DEFAULT 'graded'
);
CREATE TABLE LNM_assessment_coefficient (
    id_module INTEGER, id_evaluation_type INTEGER, date TEXT, coefficient NUMERIC
);
INSERT INTO LNM_filiere VALUES (1, 'IDU');
INSERT INTO LNM_statut VALUES (1, 'FISE');
INSERT INTO LNM_promo VALUES (1, 1, 1, 2027);
INSERT INTO LNM_etudiant VALUES (101, 'Fictif', 'Alice', 1);
INSERT INTO LNM_etudiant VALUES (102, 'Fictif', 'Bruno', 1);
INSERT INTO MAQUETTE_module VALUES (1, 'INFO1', 'Bases', 7);
INSERT INTO MAQUETTE_module VALUES (2, 'INFO2', 'Réseaux', 7);
INSERT INTO MAQUETTE_learning_unit VALUES (1, 1, 'UE1', 'Informatique');
INSERT INTO MAQUETTE_module_as_learning_unit VALUES (1, 1);
INSERT INTO MAQUETTE_module_as_learning_unit VALUES (2, 1);
INSERT INTO LNM_evaluation_type VALUES (1, 'DS');
"""

ASSESSMENT_DATE_BY_DAY = {day: f"2026-10-0{day} 10:00:00" for day in range(1, 5)}


class GradesDatabase:
    def __init__(self, connect: sqlite3.Connection) -> None:
        self.raw = connect

    def grade(
        self, student: int, day: int, grade: str | None, status: str = "graded", module: int = 1
    ) -> None:
        self.raw.execute(
            "INSERT INTO ETU_classical_evaluation VALUES (?, 1, ?, ?, ?, ?)",
            (student, grade, ASSESSMENT_DATE_BY_DAY[day], module, status),
        )

    def assessment_coefficient(self, day: int, coefficient: str, module: int = 1) -> None:
        self.raw.execute(
            "INSERT INTO LNM_assessment_coefficient VALUES (?, 1, ?, ?)",
            (module, ASSESSMENT_DATE_BY_DAY[day], coefficient),
        )

    def module_coefficient(self, module: int, coefficient: str) -> None:
        self.raw.execute(
            "INSERT INTO MAQUETTE_module_coefficient VALUES (?, 1, ?)", (module, coefficient)
        )


@pytest.fixture
def grades(monkeypatch: pytest.MonkeyPatch) -> Iterator[GradesDatabase]:
    sqlite3.register_adapter(Decimal, str)
    sqlite3.register_adapter(datetime, lambda instant: instant.isoformat(sep=" "))
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def _register_mysql_functions(dbapi: sqlite3.Connection, _record: object) -> None:
        dbapi.create_function("DATE_FORMAT", 2, lambda day, _fmt: day.replace(" ", "T"))
        dbapi.create_function("CONCAT", -1, lambda *parts: "".join(str(part) for part in parts))

    @contextmanager
    def _connect() -> Iterator[Connection]:
        with engine.begin() as connection:
            yield connection

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        raw = cast("sqlite3.Connection", connection.connection.dbapi_connection)
    raw.executescript(SCHEMA)
    monkeypatch.setattr(api_dependencies, "get_connection", _connect)
    yield GradesDatabase(raw)
    engine.dispose()
