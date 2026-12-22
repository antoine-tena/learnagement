"""Les requêtes que MySQL et PostgreSQL n'écrivent pas pareil (learnagement#T-39)."""

from collections.abc import Sequence

from sqlalchemy import Connection

from db.connection import is_postgres

MYSQL_DIALECT = "mysql"


def upsert_clause(conflict_column: str, updated_columns: Sequence[str]) -> str:
    """La fin d'un `INSERT` qui met à jour la ligne déjà présente pour `conflict_column`."""
    if is_postgres():
        updates = ", ".join(f"{column} = EXCLUDED.{column}" for column in updated_columns)
        return f"ON CONFLICT ({conflict_column}) DO UPDATE SET {updates}"
    updates = ", ".join(f"{column} = VALUES({column})" for column in updated_columns)
    return f"ON DUPLICATE KEY UPDATE {updates}"


def distinct_list(column: str, separator: str = ", ") -> str:
    """Les valeurs distinctes de `column`, triées et réunies en une chaîne."""
    if is_postgres():
        return f"STRING_AGG(DISTINCT {column}, '{separator}' ORDER BY {column})"
    return f"GROUP_CONCAT(DISTINCT {column} ORDER BY {column} SEPARATOR '{separator}')"


def upsert_opening(conn: Connection, conflict_column: str) -> str:
    """Le début de la même clause, pour des affectations écrites à la main."""
    if conn.dialect.name == MYSQL_DIALECT:
        return "ON DUPLICATE KEY UPDATE"
    return f"ON CONFLICT ({conflict_column}) DO UPDATE SET"
