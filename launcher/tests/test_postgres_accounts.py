"""Les comptes que le lanceur crée sur PostgreSQL : droits de l'API et administrateur."""

import sqlite3

import pytest

from launcher import db_postgres


@pytest.fixture
def executed_sql(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    statements: list[str] = []
    monkeypatch.setattr(db_postgres, "run_postgres", lambda sql, **_: statements.append(sql))
    monkeypatch.setenv("POSTGRES_API_USER", "learnagement_api")
    monkeypatch.setenv("POSTGRES_API_PASSWORD", "not-a-real-password")
    monkeypatch.setenv("POSTGRES_DB", "learnagement")
    return statements


def test_api_role_can_read_views_created_after_the_grant(executed_sql: list[str]) -> None:
    """Au premier démarrage, les vues ExplicitSecondaryKs_* sont créées après le compte."""
    db_postgres.ensure_postgres_api_user()

    assert (
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "learnagement_api";'
    ) in executed_sql[0]


def test_administrator_takes_the_next_free_person_number(executed_sql: list[str]) -> None:
    """Depuis V0.5.2, aucune identité ne numérote les personnes : le numéro vient d'`account_id`."""
    database = sqlite3.connect(":memory:")
    database.executescript(
        "CREATE TABLE LNM_administratif (id_administratif INTEGER NOT NULL, nom TEXT,"
        " prenom TEXT, mail TEXT UNIQUE, login TEXT, password TEXT, password_updated INTEGER);"
        "CREATE VIEW account_id AS SELECT 41 AS id UNION ALL SELECT id_administratif"
        " FROM LNM_administratif;"
    )

    db_postgres.create_postgres_administrator("hashed")
    database.executescript(executed_sql[0])
    database.executescript(executed_sql[0])

    rows = database.execute("SELECT id_administratif, mail FROM LNM_administratif").fetchall()
    assert rows == [(42, "administrator@lnm.fr")]
