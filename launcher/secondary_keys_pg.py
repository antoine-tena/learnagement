"""Requêtes `information_schema` PostgreSQL 17 pour les vues ExplicitSecondaryKs_*."""

from collections.abc import Callable

type QueryRows = Callable[[str], list[list[str]]]


def _pg_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def quote_column(qualified_column: str) -> str:
    """`table.colonne` avec la colonne entre guillemets : sa casse est gardée."""
    table, column = qualified_column.split(".", 1)
    return f'{table}."{column}"'


def tables_without_secondary_key_query() -> str:
    return (
        "SELECT DISTINCT tc.table_name "
        "FROM information_schema.table_constraints AS tc "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.table_name NOT IN ("
        "SELECT table_name FROM information_schema.table_constraints "
        "WHERE table_schema = current_schema() "
        "AND constraint_type = 'UNIQUE' "
        "AND LOWER(constraint_name) LIKE 'secondary_%')"
    )


def misnamed_primary_keys_query() -> str:
    return (
        "SELECT DISTINCT kcu.table_name "
        "FROM information_schema.table_constraints AS tc "
        "JOIN information_schema.key_column_usage AS kcu "
        "  ON tc.constraint_name = kcu.constraint_name "
        " AND tc.table_schema = kcu.table_schema "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.constraint_type = 'PRIMARY KEY' "
        "AND kcu.table_name IN ("
        "SELECT k.table_name FROM information_schema.table_constraints AS t "
        "JOIN information_schema.key_column_usage AS k "
        "  ON t.constraint_name = k.constraint_name AND t.table_schema = k.table_schema "
        "WHERE t.table_schema = current_schema() AND t.constraint_type = 'PRIMARY KEY' "
        "GROUP BY k.table_name HAVING COUNT(*) = 1) "
        "AND TRIM(SUBSTRING(kcu.table_name FROM STRPOS(kcu.table_name, '_'))) "
        "!= TRIM(SUBSTRING(kcu.column_name FROM STRPOS(kcu.column_name, '_')))"
    )


def linked_tables_query() -> str:
    return (
        "SELECT DISTINCT tc.table_name "
        "FROM information_schema.table_constraints AS tc "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.constraint_type = 'FOREIGN KEY' "
        "AND tc.table_name NOT IN ("
        "SELECT k.table_name FROM information_schema.table_constraints AS t "
        "JOIN information_schema.key_column_usage AS k "
        "  ON t.constraint_name = k.constraint_name AND t.table_schema = k.table_schema "
        "WHERE t.table_schema = current_schema() AND t.constraint_type = 'PRIMARY KEY' "
        "GROUP BY k.table_name HAVING COUNT(*) >= 2)"
    )


def leaf_tables_query() -> str:
    return (
        "SELECT DISTINCT tc.table_name "
        "FROM information_schema.table_constraints AS tc "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.table_name NOT IN ("
        "SELECT table_name FROM information_schema.table_constraints "
        "WHERE table_schema = current_schema() AND constraint_type = 'FOREIGN KEY')"
    )


def get_primary_key_fields(query_rows: QueryRows, table: str) -> list[str]:
    sql = (
        "SELECT kcu.column_name "
        "FROM information_schema.table_constraints AS tc "
        "JOIN information_schema.key_column_usage AS kcu "
        "  ON tc.constraint_name = kcu.constraint_name "
        " AND tc.table_schema = kcu.table_schema "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.constraint_type = 'PRIMARY KEY' "
        f"AND LOWER(tc.table_name) = LOWER({_pg_quote(table)}) "
        "ORDER BY kcu.ordinal_position"
    )
    return [row[0] for row in query_rows(sql) if row]


def get_secondary_key_fields(query_rows: QueryRows, table: str) -> list[str]:
    sql = (
        "SELECT kcu.column_name "
        "FROM information_schema.table_constraints AS tc "
        "JOIN information_schema.key_column_usage AS kcu "
        "  ON tc.constraint_name = kcu.constraint_name "
        " AND tc.table_schema = kcu.table_schema "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.constraint_type = 'UNIQUE' "
        "AND LOWER(tc.constraint_name) LIKE 'secondary_%' "
        f"AND LOWER(tc.table_name) = LOWER({_pg_quote(table)}) "
        "ORDER BY kcu.ordinal_position"
    )
    return [row[0] for row in query_rows(sql) if row]


def get_foreign_keys(query_rows: QueryRows, table: str) -> dict[str, str]:
    sql = (
        "SELECT kcu.column_name, ccu.table_name "
        "FROM information_schema.table_constraints AS tc "
        "JOIN information_schema.key_column_usage AS kcu "
        "  ON tc.constraint_name = kcu.constraint_name "
        " AND tc.table_schema = kcu.table_schema "
        "JOIN information_schema.constraint_column_usage AS ccu "
        "  ON tc.constraint_name = ccu.constraint_name "
        " AND tc.table_schema = ccu.table_schema "
        "WHERE tc.table_schema = current_schema() "
        "AND tc.constraint_type = 'FOREIGN KEY' "
        f"AND LOWER(tc.table_name) = LOWER({_pg_quote(table)})"
    )
    return {row[0]: row[1] for row in query_rows(sql) if len(row) >= 2 and row[1]}
