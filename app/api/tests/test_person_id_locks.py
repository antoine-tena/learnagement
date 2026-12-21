"""Tests des verrous consultatifs et transactions de numéro de personne (T-71)."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import Connection, text

from db.person_id import (
    MYSQL_LOCK_ACQUIRED,
    _acquire_db_lock,
    _release_db_lock,
    allocate_person_id,
    person_id_transaction,
)
from tests.test_person_id import EXPECTED_CONCURRENT_COUNT, _setup_sqlite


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
