"""Tests du numéro de personne unique attribué par l'API (learnagement#T-71, ADR 0003)."""

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import Connection, Engine, create_engine, text

import auth.authenticate_cas as cas_pkg
from auth.authenticate_cas.provisioning import _create_cas_user
from auth.authenticate_cas.schemas import CasUserProvision
from db.person_id import (
    MYSQL_LOCK_ACQUIRED,
    _acquire_db_lock,
    _release_db_lock,
    allocate_person_id,
    person_id_transaction,
)
from system.check.requests_base import BASE_REQUESTS

SCHEMA_SQL = """
CREATE TABLE LNM_promo (id_promo INTEGER PRIMARY KEY);
CREATE TABLE ExplicitSecondaryKs_LNM_promo (
    id_promo INTEGER PRIMARY KEY,
    ExplicitSecondaryK TEXT NOT NULL
);
CREATE TABLE LNM_etudiant (
    id_etudiant INTEGER PRIMARY KEY,
    nom TEXT,
    prenom TEXT,
    mail TEXT UNIQUE,
    login TEXT UNIQUE,
    intern_account INTEGER DEFAULT 0,
    password TEXT,
    id_promo INTEGER
);
CREATE TABLE LNM_enseignant (
    id_enseignant INTEGER PRIMARY KEY,
    nom TEXT,
    prenom TEXT,
    mail TEXT UNIQUE,
    login TEXT UNIQUE,
    intern_account INTEGER DEFAULT 0,
    password TEXT
);
CREATE TABLE LNM_administratif (
    id_administratif INTEGER PRIMARY KEY,
    nom TEXT,
    prenom TEXT,
    mail TEXT UNIQUE,
    login TEXT UNIQUE,
    intern_account INTEGER DEFAULT 0,
    password TEXT
);
CREATE TABLE LNM_role (id_role INTEGER PRIMARY KEY, role TEXT UNIQUE);
CREATE TABLE LNM_enseignant_as_role (
    id_enseignant INTEGER NOT NULL,
    id_role INTEGER NOT NULL,
    PRIMARY KEY (id_enseignant, id_role)
);
CREATE TABLE LNM_enseignant_responsabilites (
    id_enseignant_responsabilites INTEGER PRIMARY KEY,
    id_enseignant INTEGER NOT NULL,
    id_responsabilite INTEGER NOT NULL
);
CREATE VIEW account_id AS
    SELECT id_etudiant AS id, 'LNM_etudiant' AS source_table FROM LNM_etudiant
    UNION ALL
    SELECT id_enseignant AS id, 'LNM_enseignant' AS source_table FROM LNM_enseignant
    UNION ALL
    SELECT id_administratif AS id, 'LNM_administratif' AS source_table FROM LNM_administratif;
INSERT INTO LNM_promo VALUES (1);
INSERT INTO ExplicitSecondaryKs_LNM_promo VALUES (1, 'IDU FISE 4 Annecy');
"""

EXPECTED_CONCURRENT_COUNT = 2
EXPECTED_TOTAL_PEOPLE = 4
DUPLICATE_PERSON_ID = 42


def _setup_sqlite(db_path: Path) -> Engine:
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    raw = engine.raw_connection()
    try:
        raw.executescript(SCHEMA_SQL)
        raw.commit()
    finally:
        raw.close()
    return engine


def _provision(login: str, role_group: str) -> CasUserProvision:
    return CasUserProvision(
        login=login,
        email=f"{login}@example.org",
        nom="Fictif",
        prenom="Test",
        members=[f"cn={role_group},ou=polytech,dc=usmb,dc=fr"],
    )


def test_creating_student_then_teacher_assigns_distinct_ids(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cas 1 : création d'un étudiant puis d'un enseignant -> max(account_id) + 1."""
    engine = _setup_sqlite(tmp_path / "people.db")
    monkeypatch.setenv(
        "CAS_ETUDIANTS_2_PROMO",
        '[{"groupe": "idu4-fise", "promo": "IDU FISE 4 Annecy"}]',
    )

    @contextmanager
    def get_conn() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    monkeypatch.setattr(cas_pkg, "get_connection", get_conn)
    monkeypatch.setattr(cas_pkg, "get_user", lambda login: login)

    _create_cas_user(_provision("etu1", "idu4-fise"), "etudiant")
    _create_cas_user(_provision("ens1", "enseignants"), "enseignant")
    _create_cas_user(_provision("adm1", "administratif"), "administratif")

    with engine.connect() as conn:
        student_id = conn.execute(
            text("SELECT id_etudiant FROM LNM_etudiant WHERE login = 'etu1'")
        ).scalar_one()
        teacher_id = conn.execute(
            text("SELECT id_enseignant FROM LNM_enseignant WHERE login = 'ens1'")
        ).scalar_one()
        staff_id = conn.execute(
            text("SELECT id_administratif FROM LNM_administratif WHERE login = 'adm1'")
        ).scalar_one()

    assert student_id == 1
    assert teacher_id == student_id + 1
    assert staff_id == teacher_id + 1


def test_concurrent_creations_assign_distinct_ids(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cas 2 : deux créations simultanées sur deux connexions -> deux numéros différents."""
    engine = _setup_sqlite(tmp_path / "concurrent.db")
    barrier = threading.Barrier(EXPECTED_CONCURRENT_COUNT)
    errors: list[Exception] = []

    @contextmanager
    def get_conn() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    monkeypatch.setattr(cas_pkg, "get_connection", get_conn)
    monkeypatch.setattr(cas_pkg, "get_user", lambda login: login)

    def worker(login: str, role: str, group: str) -> None:
        try:
            barrier.wait()
            _create_cas_user(_provision(login, group), role)
        except Exception as exc:
            errors.append(exc)

    threads = [
        threading.Thread(target=worker, args=("ens_a", "enseignant", "enseignants")),
        threading.Thread(target=worker, args=("adm_b", "administratif", "administratif")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    with engine.connect() as conn:
        ids = [
            row[0] for row in conn.execute(text("SELECT id FROM account_id ORDER BY id")).fetchall()
        ]
    assert ids == [1, 2]


def test_manual_duplicate_id_is_detected_by_admin_check_query(tmp_path: Path) -> None:
    """Cas 3 (API) : une ligne insérée à la main avec un numéro déjà pris est détectée."""
    engine = _setup_sqlite(tmp_path / "duplicates.db")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO LNM_etudiant (id_etudiant, nom, prenom, mail, login, id_promo) "
                "VALUES (:id, 'A', 'B', 'a@example.org', 'a', 1)"
            ),
            {"id": DUPLICATE_PERSON_ID},
        )
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant (id_enseignant, nom, prenom, mail, login) "
                "VALUES (:id, 'C', 'D', 'c@example.org', 'c')"
            ),
            {"id": DUPLICATE_PERSON_ID},
        )
        duplicates_request = BASE_REQUESTS["get_person_id_duplicates"]["request"]
        assert isinstance(duplicates_request, str)
        rows = conn.execute(text(duplicates_request)).fetchall()

    assert [(r[0], r[1]) for r in rows] == [
        (DUPLICATE_PERSON_ID, "LNM_enseignant"),
        (DUPLICATE_PERSON_ID, "LNM_etudiant"),
    ]


def test_teacher_keeps_same_roles_and_responsibilities_after_renumbering(tmp_path: Path) -> None:
    """Cas 5 : après renumérotation, un enseignant garde exactement ses rôles et responsabilités."""
    engine = _setup_sqlite(tmp_path / "teacher.db")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO LNM_role VALUES (1, 'responsable_stages')"))
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant (id_enseignant, nom, prenom, mail, login) "
                "VALUES (1, 'Prof', 'Ada', 'ada@example.org', 'ada')"
            )
        )
        conn.execute(text("INSERT INTO LNM_enseignant_as_role VALUES (1, 1)"))
        conn.execute(text("INSERT INTO LNM_enseignant_responsabilites VALUES (10, 1, 3)"))
        conn.execute(
            text(
                "INSERT INTO LNM_etudiant (id_etudiant, nom, prenom, mail, login, id_promo) "
                "VALUES (1, 'Etu', 'Bob', 'bob@example.org', 'bob', 1)"
            )
        )
        # Renumérotation style V0.5.1 : les enseignants restent intacts, les étudiants se décalent.
        conn.execute(text("UPDATE LNM_etudiant SET id_etudiant = id_etudiant + 1"))

        roles = [
            row[0]
            for row in conn.execute(
                text(
                    "SELECT r.role FROM LNM_role r "
                    "JOIN LNM_enseignant_as_role er ON er.id_role = r.id_role "
                    "JOIN LNM_enseignant e ON e.id_enseignant = er.id_enseignant "
                    "WHERE e.login = 'ada'"
                )
            ).fetchall()
        ]
        resps = [
            row[0]
            for row in conn.execute(
                text(
                    "SELECT resp.id_responsabilite FROM LNM_enseignant_responsabilites resp "
                    "JOIN LNM_enseignant e ON e.id_enseignant = resp.id_enseignant "
                    "WHERE e.login = 'ada'"
                )
            ).fetchall()
        ]

    assert roles == ["responsable_stages"]
    assert resps == [3]


def test_account_id_view_counts_every_person_in_all_three_tables(tmp_path: Path) -> None:
    """Cas 6 : la vue account_id contient autant de lignes que de personnes sur les trois tables."""
    engine = _setup_sqlite(tmp_path / "count.db")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO LNM_etudiant (id_etudiant, nom, prenom, mail, login, id_promo) "
                "VALUES (1, 'E1', 'P1', 'e1@example.org', 'e1', 1), "
                "(2, 'E2', 'P2', 'e2@example.org', 'e2', 1)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant (id_enseignant, nom, prenom, mail, login) "
                "VALUES (3, 'T1', 'P3', 't1@example.org', 't1')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO LNM_administratif (id_administratif, nom, prenom, mail, login) "
                "VALUES (4, 'A1', 'P4', 'a1@example.org', 'a1')"
            )
        )
        count = conn.execute(text("SELECT COUNT(*) FROM account_id")).scalar_one()
        next_id = allocate_person_id(conn)

    assert count == EXPECTED_TOTAL_PEOPLE
    assert next_id == EXPECTED_TOTAL_PEOPLE + 1


def test_mysql_and_postgres_advisory_locks() -> None:
    """Couvre l'acquisition et la libération des verrous MySQL et PostgreSQL."""
    mysql_conn = MagicMock()
    mysql_conn.dialect.name = "mysql"
    mysql_conn.execute.return_value.scalar.return_value = MYSQL_LOCK_ACQUIRED
    _acquire_db_lock(mysql_conn)
    _release_db_lock(mysql_conn)
    assert mysql_conn.execute.call_count == EXPECTED_CONCURRENT_COUNT

    mysql_conn.execute.return_value.scalar.return_value = 0
    with pytest.raises(TimeoutError):
        _acquire_db_lock(mysql_conn)

    pg_conn = MagicMock()
    pg_conn.dialect.name = "postgresql"
    _acquire_db_lock(pg_conn)
    _release_db_lock(pg_conn)
    assert pg_conn.execute.call_count == EXPECTED_CONCURRENT_COUNT


def test_person_id_transaction_commits_before_releasing_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _setup_sqlite(tmp_path / "tx.db")
    monkeypatch.setattr("db.person_id.get_engine", lambda: engine)
    with person_id_transaction() as conn:
        person_id = allocate_person_id(conn)
        conn.execute(
            text(
                "INSERT INTO LNM_administratif (id_administratif, nom, prenom, mail, login) "
                "VALUES (:id, 'Admin', 'Test', 'admin@example.org', 'admin')"
            ),
            {"id": person_id},
        )
    with engine.connect() as conn:
        assert conn.execute(text("SELECT id FROM account_id")).scalar_one() == 1


def test_person_id_transaction_handles_autobegun_lock_query(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reproduit l'autobegin SQLAlchemy 2.0 provoqué par GET_LOCK / pg_advisory_lock."""
    engine = _setup_sqlite(tmp_path / "autobegin.db")
    monkeypatch.setattr("db.person_id.get_engine", lambda: engine)

    def lock_with_sql(conn: Connection) -> None:
        conn.execute(text("SELECT 1"))

    def unlock_with_sql(conn: Connection) -> None:
        conn.execute(text("SELECT 1"))

    monkeypatch.setattr("db.person_id._acquire_db_lock", lock_with_sql)
    monkeypatch.setattr("db.person_id._release_db_lock", unlock_with_sql)

    with person_id_transaction() as conn:
        person_id = allocate_person_id(conn)
        conn.execute(
            text(
                "INSERT INTO LNM_administratif (id_administratif, nom, prenom, mail, login) "
                "VALUES (:id, 'Admin', 'Lock', 'lock@example.org', 'lock')"
            ),
            {"id": person_id},
        )
    with engine.connect() as conn:
        assert conn.execute(text("SELECT id FROM account_id")).scalar_one() == 1
