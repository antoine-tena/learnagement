"""Ce que le SQL écrit à la main demande en plus, pareil pour MySQL et PostgreSQL."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import Connection

SQL_TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def utc_timestamp(seconds_ago: int = 0) -> str:
    """L'instant UTC, moins `seconds_ago`, pour une colonne sans fuseau."""
    moment = datetime.now(UTC) - timedelta(seconds=seconds_ago)
    return moment.strftime(SQL_TIMESTAMP_FORMAT)


def row_lock_clause(conn: Connection | None) -> str:
    """Fin d'un SELECT qui verrouille ses lignes jusqu'au bout de la transaction.

    SQLite, la base des tests, n'a pas de verrou de ligne.
    """
    dialect = getattr(getattr(conn, "dialect", None), "name", "")
    return "" if dialect == "sqlite" else " FOR UPDATE"
