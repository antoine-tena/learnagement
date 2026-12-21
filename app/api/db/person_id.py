"""Attribution unique des numéros de personnes sur les trois tables (ADR 0003).

Chaque création d'étudiant, d'enseignant ou d'administratif passe par une transaction
verrouillée qui lit `MAX(id) + 1` sur la vue `account_id`, afin que deux créations
simultanées ne produisent jamais le même numéro.
"""

import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager

from sqlalchemy import Connection, text

from db.connection import get_connection, get_engine

MYSQL_LOCK_NAME = "learnagement_person_id"
MYSQL_LOCK_TIMEOUT_SECONDS = 10
MYSQL_LOCK_ACQUIRED = 1
POSTGRES_LOCK_KEY = 710003
NEXT_PERSON_ID_SQL = "SELECT COALESCE(MAX(id), 0) + 1 FROM account_id"

_sqlite_lock = threading.Lock()


def _dialect_name(conn: Connection) -> str:
    return getattr(getattr(conn, "dialect", None), "name", "")


def _acquire_db_lock(conn: Connection) -> None:
    dialect = _dialect_name(conn)
    if "mysql" in dialect:
        acquired = conn.execute(
            text("SELECT GET_LOCK(:name, :timeout)"),
            {"name": MYSQL_LOCK_NAME, "timeout": MYSQL_LOCK_TIMEOUT_SECONDS},
        ).scalar()
        if acquired != MYSQL_LOCK_ACQUIRED:
            raise TimeoutError("Impossible d'obtenir le verrou d'identifiant personne")
    elif "postgresql" in dialect:
        conn.execute(text("SELECT pg_advisory_lock(:key)"), {"key": POSTGRES_LOCK_KEY})
    elif "sqlite" in dialect:
        _sqlite_lock.acquire()


def _release_db_lock(conn: Connection) -> None:
    dialect = _dialect_name(conn)
    if "mysql" in dialect:
        conn.execute(text("SELECT RELEASE_LOCK(:name)"), {"name": MYSQL_LOCK_NAME})
    elif "postgresql" in dialect:
        conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": POSTGRES_LOCK_KEY})
    elif "sqlite" in dialect and _sqlite_lock.locked():
        _sqlite_lock.release()


def allocate_person_id(conn: Connection) -> int:
    """Calcule le prochain numéro de personne unique (`MAX(id) + 1` sur `account_id`)."""
    next_id = conn.execute(text(NEXT_PERSON_ID_SQL)).scalar_one()
    return int(next_id)


def _end_autobegun_transaction(conn: Connection) -> None:
    """Clôture la transaction ouverte automatiquement par SQLAlchemy 2.0 lors du verrou."""
    if conn.in_transaction():
        conn.rollback()


@contextmanager
def person_id_transaction(
    connection_factory: Callable[[], AbstractContextManager[Connection]] = get_connection,
) -> Iterator[Connection]:
    """Ouvre une transaction verrouillée pour créer une ou plusieurs personnes.

    Le verrou est libéré après le commit (ou le rollback) pour que la transaction suivante
    lise toujours les numéros déjà validés dans `account_id`.
    """
    if connection_factory is get_connection:
        with get_engine().connect() as conn:
            _acquire_db_lock(conn)
            _end_autobegun_transaction(conn)
            try:
                with conn.begin():
                    yield conn
            finally:
                _release_db_lock(conn)
                _end_autobegun_transaction(conn)
        return

    with _sqlite_lock, connection_factory() as conn:
        yield conn
