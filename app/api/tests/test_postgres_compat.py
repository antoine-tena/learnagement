"""Tests de compatibilité PostgreSQL 17 de l'API (connexion et casse des logins, T-39)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, text

from api.dependencies.user_loader import _fetch_administratif, _fetch_enseignant, _fetch_etudiant
from db.connection import build_database_url
from domains.account_activation.service import activate, create_activation, has_intern_account


def test_build_database_url_mysql_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DB_ENGINE", raising=False)
    monkeypatch.delenv("DB_DRIVER", raising=False)
    monkeypatch.setenv("MYSQL_API_USER_LOGIN", "api_user")
    monkeypatch.setenv("MYSQL_API_USER_PASSWORD", "api_pass")
    monkeypatch.setenv("MYSQL_SERVER", "mysql-host")
    monkeypatch.setenv("MYSQL_PORT", "3306")
    monkeypatch.setenv("MYSQL_DB", "learnagement")

    url = build_database_url()
    assert url.drivername == "mysql+mysqlconnector"
    assert url.username == "api_user"
    assert url.host == "mysql-host"
    assert url.port == 3306
    assert url.database == "learnagement"


def test_build_database_url_postgres(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_ENGINE", "postgres")
    monkeypatch.delenv("DB_DRIVER", raising=False)
    monkeypatch.setenv("POSTGRES_API_USER", "pg_api_user")
    monkeypatch.setenv("POSTGRES_API_PASSWORD", "pg_api_pass")
    monkeypatch.setenv("POSTGRES_SERVER", "pg-host")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_DB", "learnagement")

    url = build_database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.username == "pg_api_user"
    assert url.host == "pg-host"
    assert url.port == 5432
    assert url.database == "learnagement"


def test_postgres_engine_has_its_driver_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    """`create_engine` importe le pilote : sans lui, l'API ne démarre pas sur PostgreSQL."""
    monkeypatch.setenv("DB_ENGINE", "postgres")
    monkeypatch.delenv("DB_DRIVER", raising=False)
    monkeypatch.setenv("POSTGRES_SERVER", "pg-host")

    engine = create_engine(build_database_url())

    assert engine.dialect.driver == "psycopg"


def test_login_lookup_is_case_insensitive_on_case_sensitive_engine() -> None:
    """SQLite (comme PostgreSQL) compare `=` en sensible à la casse : LOWER(login) est requis."""
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(
            text("""
                CREATE TABLE LNM_administratif (
                    id_administratif INTEGER PRIMARY KEY,
                    nom TEXT, prenom TEXT, mail TEXT, login TEXT,
                    intern_account INTEGER DEFAULT 1, password TEXT, password_updated INTEGER
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE ExplicitSecondaryKs_LNM_administratif (
                    id_administratif INTEGER PRIMARY KEY, ExplicitSecondaryK TEXT
                )
            """)
        )
        conn.execute(text("CREATE TABLE LNM_role (id_role INTEGER PRIMARY KEY, role TEXT)"))
        conn.execute(
            text("CREATE TABLE LNM_administratif_as_role (id_administratif INTEGER, id_role INT)")
        )
        conn.execute(
            text("""
                CREATE TABLE LNM_enseignant (
                    id_enseignant INTEGER PRIMARY KEY,
                    nom TEXT, prenom TEXT, mail TEXT, login TEXT,
                    intern_account INTEGER DEFAULT 1, password TEXT, password_updated INTEGER
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE ExplicitSecondaryKs_LNM_enseignant (
                    id_enseignant INTEGER PRIMARY KEY, ExplicitSecondaryK TEXT
                )
            """)
        )
        conn.execute(
            text("CREATE TABLE LNM_enseignant_as_role (id_enseignant INTEGER, id_role INTEGER)")
        )
        conn.execute(
            text("""
                CREATE TABLE LNM_responsabilite (
                    id_responsabilite INTEGER PRIMARY KEY, type_objet TEXT
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE LNM_enseignant_responsabilites (
                    id_enseignant_responsabilites INTEGER PRIMARY KEY,
                    id_enseignant INTEGER, id_responsabilite INTEGER
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE LNM_enseignant_responsabilite_dimensions (
                    id_enseignant_responsabilites INTEGER, dimension TEXT, valeur TEXT
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE LNM_etudiant (
                    id_etudiant INTEGER PRIMARY KEY,
                    nom TEXT, prenom TEXT, mail TEXT, login TEXT,
                    intern_account INTEGER DEFAULT 1, password TEXT, password_updated INTEGER
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE ExplicitSecondaryKs_LNM_etudiant (
                    id_etudiant INTEGER PRIMARY KEY, ExplicitSecondaryK TEXT
                )
            """)
        )
        conn.execute(
            text("""
                CREATE TABLE LNM_account_activation (
                    id_account_activation INTEGER PRIMARY KEY AUTOINCREMENT,
                    token_digest TEXT, login TEXT, id_administratif INTEGER,
                    expires_at TIMESTAMP, used_at TIMESTAMP
                )
            """)
        )
        conn.execute(
            text("""
                INSERT INTO LNM_administratif VALUES
                (1, 'Admin', 'Demo', 'admin.demo@example.org', 'admin.demo@example.org', 1, 'h', 0)
            """)
        )
        conn.execute(text("INSERT INTO ExplicitSecondaryKs_LNM_administratif VALUES (1, 'Admin')"))
        conn.execute(
            text("""
                INSERT INTO LNM_enseignant VALUES
                (2, 'Prof', 'Demo', 'prof.demo@example.org', 'prof.demo@example.org', 1, 'h', 0)
            """)
        )
        conn.execute(text("INSERT INTO ExplicitSecondaryKs_LNM_enseignant VALUES (2, 'Prof')"))
        conn.execute(
            text("""
                INSERT INTO LNM_etudiant VALUES
                (3, 'Etu', 'Demo', 'etu.demo@example.org', 'etu.demo@example.org', 1, 'h', 0)
            """)
        )
        conn.execute(text("INSERT INTO ExplicitSecondaryKs_LNM_etudiant VALUES (3, 'Etu')"))

        admin = _fetch_administratif(conn, "ADMIN.DEMO@EXAMPLE.ORG")
        prof = _fetch_enseignant(conn, "Prof.Demo@Example.Org")
        etu = _fetch_etudiant(conn, "ETU.demo@example.ORG")
        assert admin is not None and admin.id == 1
        assert prof is not None and prof.id == 2
        assert etu is not None and etu.id == 3

        assert has_intern_account(conn, "ETU.DEMO@EXAMPLE.ORG") is True
        now = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
        created = create_activation(conn, "ETU.DEMO@EXAMPLE.ORG", 1, now)
        assert created is not None
        assert activate(conn, created.token, "nouveau-mot-de-passe-123", now) is True
        new_hash = conn.execute(
            text("SELECT password FROM LNM_etudiant WHERE id_etudiant = 3")
        ).scalar_one()
        assert new_hash != "h"
