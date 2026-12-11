"""Tests de chargement d'utilisateur et provisionnement CAS via `LNM_account`."""

from collections.abc import Iterator
from contextlib import contextmanager
from unittest.mock import patch

import pytest
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.pool import StaticPool

from api.dependencies import user_loader
from auth.authenticate_cas import CasUserProvision, _create_cas_user

SCHEMA = [
    """CREATE TABLE LNM_account (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        login TEXT UNIQUE,
        mail TEXT UNIQUE COLLATE NOCASE,
        person_kind TEXT NOT NULL
    )""",
    """CREATE TABLE LNM_administratif (
        id_administratif INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT, prenom TEXT, mail TEXT, login TEXT,
        intern_account INT DEFAULT 1, password TEXT, id_account INT UNIQUE
    )""",
    """CREATE TABLE ExplicitSecondaryKs_LNM_administratif (
        id_administratif INT, ExplicitSecondaryK TEXT
    )""",
    """CREATE TABLE LNM_administratif_as_role (
        id_administratif INT, id_role INT
    )""",
    """CREATE TABLE LNM_enseignant (
        id_enseignant INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT, prenom TEXT, mail TEXT, login TEXT,
        intern_account INT DEFAULT 1, password TEXT, id_account INT UNIQUE
    )""",
    """CREATE TABLE ExplicitSecondaryKs_LNM_enseignant (
        id_enseignant INT, ExplicitSecondaryK TEXT
    )""",
    """CREATE TABLE LNM_enseignant_as_role (
        id_enseignant INT, id_role INT
    )""",
    """CREATE TABLE LNM_role (
        id_role INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT
    )""",
    """CREATE TABLE LNM_responsabilite (
        id_responsabilite INTEGER PRIMARY KEY AUTOINCREMENT, type_objet TEXT
    )""",
    """CREATE TABLE LNM_enseignant_responsabilites (
        id_enseignant_responsabilites INTEGER PRIMARY KEY AUTOINCREMENT,
        id_enseignant INT, id_responsabilite INT
    )""",
    """CREATE TABLE LNM_enseignant_responsabilite_dimensions (
        id_enseignant_responsabilites INT, dimension TEXT, valeur TEXT
    )""",
    """CREATE TABLE LNM_etudiant (
        id_etudiant INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT, prenom TEXT, mail TEXT, login TEXT,
        intern_account INT DEFAULT 1, password TEXT, id_promo INT, id_account INT UNIQUE
    )""",
    """CREATE TABLE ExplicitSecondaryKs_LNM_etudiant (
        id_etudiant INT, ExplicitSecondaryK TEXT
    )""",
]


@pytest.fixture
def engine() -> Engine:
    eng = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with eng.begin() as conn:
        for statement in SCHEMA:
            conn.execute(text(statement))
    return eng


@contextmanager
def _conn_cm(engine: Engine, *, write: bool) -> Iterator[Connection]:
    if write:
        with engine.begin() as conn:
            yield conn
    else:
        with engine.connect() as conn:
            yield conn


def test_get_user_enseignant_keeps_roles_and_responsibilities(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO LNM_account (id, login, mail, person_kind) "
                "VALUES (10, 'jdupont', 'j.dupont@univ-smb.fr', 'enseignant')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant "
                "(id_enseignant, nom, prenom, mail, login, intern_account, password, id_account) "
                "VALUES (5, 'Dupont', 'Jean', 'j.dupont@univ-smb.fr', 'jdupont', 0, NULL, 10)"
            )
        )
        conn.execute(
            text("INSERT INTO ExplicitSecondaryKs_LNM_enseignant VALUES (5, 'Jean Dupont')")
        )
        conn.execute(text("INSERT INTO LNM_role (id_role, role) VALUES (1, 'Responsable')"))
        conn.execute(text("INSERT INTO LNM_enseignant_as_role VALUES (5, 1)"))
        conn.execute(
            text(
                "INSERT INTO LNM_responsabilite (id_responsabilite, type_objet) "
                "VALUES (1, 'filiere')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant_responsabilites "
                "(id_enseignant_responsabilites, id_enseignant, id_responsabilite) VALUES (1, 5, 1)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO LNM_enseignant_responsabilite_dimensions VALUES (1, 'filiere', 'IDU')"
            )
        )

    with patch.object(
        user_loader, "get_read_connection", side_effect=lambda: _conn_cm(engine, write=False)
    ):
        user = user_loader.get_user("jdupont")

    assert user is not None
    assert user.id == 5
    assert user.main_role == "enseignant"
    assert user.roles == ["connected_user", "enseignant", "Jean Dupont", "Responsable"]
    assert user.responsibilities == [{"type_objet": "filiere", "dimensions": {"filiere": "IDU"}}]


def test_get_user_returns_none_when_account_missing(engine: Engine) -> None:
    with patch.object(
        user_loader, "get_read_connection", side_effect=lambda: _conn_cm(engine, write=False)
    ):
        assert user_loader.get_user("inconnu") is None


def test_cas_provisioning_creates_account_and_rejects_cross_table_duplicate(
    engine: Engine,
) -> None:
    import auth.authenticate_cas as cas_pkg

    student_data = CasUserProvision(
        login="jdupont",
        email="J.Dupont@univ-smb.fr",
        nom="Dupont",
        prenom="Jean",
        members=["cn=idu4-fise,ou=polytech,dc=usmb,dc=fr"],
    )
    teacher_same_login = CasUserProvision(
        login="jdupont",
        email="autre@univ-smb.fr",
        nom="Dupont",
        prenom="Jean",
        members=["cn=enseignants,ou=polytech,dc=usmb,dc=fr"],
    )
    teacher_same_mail = CasUserProvision(
        login="autre_login",
        email="j.dupont@univ-smb.fr",
        nom="Dupont",
        prenom="Jean",
        members=["cn=enseignants,ou=polytech,dc=usmb,dc=fr"],
    )

    with (
        patch.object(cas_pkg, "get_connection", side_effect=lambda: _conn_cm(engine, write=True)),
        patch.object(
            user_loader, "get_read_connection", side_effect=lambda: _conn_cm(engine, write=False)
        ),
        patch.object(cas_pkg, "get_user", side_effect=user_loader.get_user),
        patch(
            "auth.authenticate_cas.provisioning._determine_promo_from_cas_groups",
            return_value=1,
        ),
    ):
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO ExplicitSecondaryKs_LNM_etudiant VALUES (1, 'Jean Dupont')")
            )
        created = _create_cas_user(student_data, "etudiant")
        assert created is not None
        assert created.main_role == "etudiant"

        # Same login in another table -> rejected by UNIQUE, nothing written to LNM_enseignant
        _create_cas_user(teacher_same_login, "enseignant")
        # Same mail (case-insensitive) in another table -> rejected by UNIQUE, nothing written
        _create_cas_user(teacher_same_mail, "enseignant")

    with engine.connect() as conn:
        teacher_count = conn.execute(text("SELECT COUNT(*) FROM LNM_enseignant")).scalar()
        account_count = conn.execute(text("SELECT COUNT(*) FROM LNM_account")).scalar()
    assert teacher_count == 0
    assert account_count == 1
