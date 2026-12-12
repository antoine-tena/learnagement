"""Tests unitaires du chargement d'utilisateurs depuis la base de données."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import OperationalError

from api.dependencies import user_loader

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE LNM_administratif (
        id_administratif INTEGER PRIMARY KEY,
        login TEXT NOT NULL,
        password TEXT,
        prenom TEXT NOT NULL,
        nom TEXT NOT NULL,
        mail TEXT,
        intern_account INTEGER DEFAULT 0
    )
    """,
    """
    CREATE TABLE ExplicitSecondaryKs_LNM_administratif (
        id_administratif INTEGER PRIMARY KEY,
        ExplicitSecondaryK TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_role (
        id_role INTEGER PRIMARY KEY,
        role TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_administratif_as_role (
        id_administratif INTEGER NOT NULL,
        id_role INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_enseignant (
        id_enseignant INTEGER PRIMARY KEY,
        login TEXT NOT NULL,
        password TEXT,
        prenom TEXT NOT NULL,
        nom TEXT NOT NULL,
        mail TEXT,
        intern_account INTEGER DEFAULT 0
    )
    """,
    """
    CREATE TABLE ExplicitSecondaryKs_LNM_enseignant (
        id_enseignant INTEGER PRIMARY KEY,
        ExplicitSecondaryK TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_enseignant_as_role (
        id_enseignant INTEGER NOT NULL,
        id_role INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_responsabilite (
        id_responsabilite INTEGER PRIMARY KEY,
        type_objet TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_enseignant_responsabilites (
        id_enseignant_responsabilites INTEGER PRIMARY KEY,
        id_enseignant INTEGER NOT NULL,
        id_responsabilite INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_enseignant_responsabilite_dimensions (
        id_enseignant_responsabilites INTEGER NOT NULL,
        dimension TEXT NOT NULL,
        valeur TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE LNM_etudiant (
        id_etudiant INTEGER PRIMARY KEY,
        login TEXT NOT NULL,
        password TEXT,
        prenom TEXT NOT NULL,
        nom TEXT NOT NULL,
        mail TEXT,
        intern_account INTEGER DEFAULT 0
    )
    """,
    """
    CREATE TABLE ExplicitSecondaryKs_LNM_etudiant (
        id_etudiant INTEGER PRIMARY KEY,
        ExplicitSecondaryK TEXT NOT NULL
    )
    """,
)


def _build_engine() -> Engine:
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(text(statement))
    return engine


def _seed_users(engine: Engine) -> None:
    statements = (
        "INSERT INTO LNM_role VALUES (1, 'admin_extra'), (2, 'resp_stage')",
        (
            "INSERT INTO LNM_administratif VALUES "
            "(10, 'admin_active', 'hashed', 'PrenomA', 'NomA', 'a@example.test', 0),"
            "(11, 'admin_inactive', NULL, 'PrenomB', 'NomB', 'b@example.test', 1)"
        ),
        (
            "INSERT INTO ExplicitSecondaryKs_LNM_administratif VALUES "
            "(10, 'Admin_A'), (11, 'Admin_B')"
        ),
        "INSERT INTO LNM_administratif_as_role VALUES (10, 1)",
        (
            "INSERT INTO LNM_enseignant VALUES "
            "(20, 'teacher_active', 'hashed', 'PrenomC', 'NomC', 'c@example.test', 0),"
            "(21, 'teacher_inactive', '', 'PrenomD', 'NomD', 'd@example.test', 1)"
        ),
        ("INSERT INTO ExplicitSecondaryKs_LNM_enseignant VALUES (20, 'Ens_C'), (21, 'Ens_D')"),
        "INSERT INTO LNM_enseignant_as_role VALUES (20, 2)",
        "INSERT INTO LNM_responsabilite VALUES (1, 'stage'), (2, 'filiere')",
        "INSERT INTO LNM_enseignant_responsabilites VALUES (100, 20, 1), (101, 20, 2)",
        (
            "INSERT INTO LNM_enseignant_responsabilite_dimensions VALUES "
            "(100, 'filiere', 'IDU'), (100, 'niveau', 'FI4')"
        ),
        (
            "INSERT INTO LNM_etudiant VALUES "
            "(30, 'student_active', NULL, 'PrenomE', 'NomE', 'e@example.test', 0),"
            "(31, 'student_inactive', NULL, 'PrenomF', 'NomF', 'f@example.test', 1)"
        ),
        ("INSERT INTO ExplicitSecondaryKs_LNM_etudiant VALUES (30, 'Etu_E'), (31, 'Etu_F')"),
    )
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))


def _patch_read_connection(monkeypatch: pytest.MonkeyPatch, engine: Engine) -> None:
    @contextmanager
    def _fake_read_connection() -> Iterator[Connection]:
        with engine.connect() as conn:
            yield conn

    monkeypatch.setattr(user_loader, "get_read_connection", _fake_read_connection)


def test_load_enseignant_responsibilities_groups_dimensions_and_skips_null() -> None:
    rows = [
        {
            "id_enseignant_responsabilites": 1,
            "type_objet": "stage",
            "dimension": "filiere",
            "valeur": "IDU",
        },
        {
            "id_enseignant_responsabilites": 1,
            "type_objet": "stage",
            "dimension": "niveau",
            "valeur": "FI4",
        },
        {
            "id_enseignant_responsabilites": 2,
            "type_objet": "filiere",
            "dimension": None,
            "valeur": None,
        },
    ]

    grouped = user_loader.load_enseignant_responsibilities(rows)

    assert grouped == [
        {"type_objet": "stage", "dimensions": {"filiere": "IDU", "niveau": "FI4"}},
        {"type_objet": "filiere", "dimensions": {}},
    ]


def test_get_user_loads_administratif_enseignant_and_etudiant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = _build_engine()
    _seed_users(engine)
    _patch_read_connection(monkeypatch, engine)

    admin = user_loader.get_user("admin_active")
    assert admin is not None
    assert admin.main_role == "administratif"
    assert admin.roles == ["connected_user", "administratif", "Admin_A", "admin_extra"]

    teacher = user_loader.get_user("teacher_active")
    assert teacher is not None
    assert teacher.main_role == "enseignant"
    assert teacher.roles == ["connected_user", "enseignant", "Ens_C", "resp_stage"]
    assert teacher.responsibilities == [
        {"type_objet": "stage", "dimensions": {"filiere": "IDU", "niveau": "FI4"}},
        {"type_objet": "filiere", "dimensions": {}},
    ]

    student = user_loader.get_user("student_active")
    assert student is not None
    assert student.main_role == "etudiant"
    assert student.roles == ["connected_user", "etudiant", "Etu_E"]


def test_get_user_returns_none_for_inactive_or_unknown_accounts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = _build_engine()
    _seed_users(engine)
    _patch_read_connection(monkeypatch, engine)

    assert user_loader.get_user("admin_inactive") is None
    assert user_loader.get_user("teacher_inactive") is None
    assert user_loader.get_user("student_inactive") is None
    assert user_loader.get_user("unknown_login") is None


def test_get_user_maps_db_error_to_503_and_unexpected_error_to_500(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    @contextmanager
    def _failing_db() -> Iterator[Connection]:
        raise OperationalError("SELECT 1", {}, Exception("db down"))
        yield  # pragma: no cover

    monkeypatch.setattr(user_loader, "get_read_connection", _failing_db)
    with pytest.raises(HTTPException) as db_exc:
        user_loader.get_user("any_user")
    assert db_exc.value.status_code == 503

    @contextmanager
    def _failing_generic() -> Iterator[Connection]:
        raise RuntimeError("boom")
        yield  # pragma: no cover

    monkeypatch.setattr(user_loader, "get_read_connection", _failing_generic)
    with pytest.raises(HTTPException) as generic_exc:
        user_loader.get_user("any_user")
    assert generic_exc.value.status_code == 500
