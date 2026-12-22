"""Construction des vues MySQL ExplicitSecondaryKs_* au lancement de l'instance."""

import logging
from collections.abc import Callable
from typing import TypedDict

from launcher import secondary_keys_pg as pg_queries

logger = logging.getLogger(__name__)

type QueryRows = Callable[[str], list[list[str]]]
type ExecuteSQL = Callable[[str], None]


class _SecondaryKeyParts(TypedDict):
    select: list[str]
    select_prim: list[str]
    from_clause: str
    main_table: str


def _sql_quote(value: str) -> str:
    """Échappe une chaîne pour un littéral SQL entre apostrophes."""
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def _tables_without_secondary_key_query(database: str) -> str:
    db_literal = _sql_quote(database)
    return (
        "SELECT DISTINCT `TABLE_NAME` "
        "FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} "
        "AND `TABLE_NAME` NOT IN ("
        "SELECT `TABLE_NAME` FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} AND `CONSTRAINT_NAME` = 'SECONDARY')"
    )


def _misnamed_primary_keys_query(database: str) -> str:
    db_literal = _sql_quote(database)
    return (
        "SELECT DISTINCT TABLE_NAME "
        "FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} "
        "AND `CONSTRAINT_NAME` LIKE 'PRIMARY' "
        "AND TABLE_NAME IN ("
        "SELECT DISTINCT TABLE_NAME FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} AND `CONSTRAINT_NAME` LIKE 'PRIMARY' "
        "GROUP BY TABLE_NAME HAVING COUNT(*) = 1) "
        "AND TRIM(SUBSTR(TABLE_NAME, LOCATE('_', TABLE_NAME))) != "
        "TRIM(SUBSTR(COLUMN_NAME, LOCATE('_', COLUMN_NAME)))"
    )


def _linked_tables_query(database: str) -> str:
    db_literal = _sql_quote(database)
    return (
        "SELECT DISTINCT `TABLE_NAME` "
        "FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} "
        "AND `CONSTRAINT_NAME` LIKE 'FK%' "
        "AND `TABLE_NAME` NOT IN ("
        "SELECT `TABLE_NAME` FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} AND `CONSTRAINT_NAME` = 'PRIMARY' "
        "GROUP BY `TABLE_NAME` HAVING COUNT(0) >= 2)"
    )


def _leaf_tables_query(database: str) -> str:
    db_literal = _sql_quote(database)
    return (
        "SELECT DISTINCT `TABLE_NAME` "
        "FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} "
        "AND `TABLE_NAME` NOT IN ("
        "SELECT `TABLE_NAME` FROM `information_schema`.`KEY_COLUMN_USAGE` "
        f"WHERE `TABLE_SCHEMA` = {db_literal} AND `CONSTRAINT_NAME` LIKE 'FK%')"
    )


def _get_primary_key_fields(
    query_rows: QueryRows, database: str, table: str, *, engine: str = "mysql"
) -> list[str]:
    if engine == "postgres":
        return pg_queries.get_primary_key_fields(query_rows, table)
    sql = (
        "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
        f"WHERE TABLE_SCHEMA = {_sql_quote(database)} "
        f"AND COLUMN_KEY = 'PRI' AND TABLE_NAME = {_sql_quote(table)}"
    )
    return [row[0] for row in query_rows(sql) if row]


def _get_secondary_key_fields(
    query_rows: QueryRows, database: str, table: str, *, engine: str = "mysql"
) -> list[str]:
    if engine == "postgres":
        return pg_queries.get_secondary_key_fields(query_rows, table)
    sql = (
        "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.STATISTICS "
        f"WHERE TABLE_SCHEMA = {_sql_quote(database)} "
        f"AND TABLE_NAME = {_sql_quote(table)} AND INDEX_NAME = 'SECONDARY'"
    )
    return [row[0] for row in query_rows(sql) if row]


def _get_foreign_keys(
    query_rows: QueryRows, database: str, table: str, *, engine: str = "mysql"
) -> dict[str, str]:
    if engine == "postgres":
        return pg_queries.get_foreign_keys(query_rows, table)
    sql = (
        "SELECT COLUMN_NAME, REFERENCED_TABLE_NAME "
        "FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE "
        f"WHERE REFERENCED_TABLE_SCHEMA = {_sql_quote(database)} "
        f"AND TABLE_NAME = {_sql_quote(table)}"
    )
    return {row[0]: row[1] for row in query_rows(sql) if len(row) >= 2 and row[1] != "NULL"}


def _build_parts(
    query_rows: QueryRows, database: str, table: str, *, engine: str = "mysql"
) -> _SecondaryKeyParts:
    primary_keys = _get_primary_key_fields(query_rows, database, table, engine=engine)
    foreign_keys = _get_foreign_keys(query_rows, database, table, engine=engine)
    secondary_keys = _get_secondary_key_fields(query_rows, database, table, engine=engine)

    parts: _SecondaryKeyParts = {
        "select": [],
        "select_prim": [f"{table}.{pk}" for pk in primary_keys],
        "from_clause": "",
        "main_table": table,
    }

    for field in secondary_keys:
        if field in foreign_keys:
            referenced = foreign_keys[field]
            sub = _build_parts(query_rows, database, referenced, engine=engine)
            parts["select"].extend(sub["select"])
            parts["select_prim"].extend(sub["select_prim"])
            sub_table = sub["main_table"]
            sub_primary = _get_primary_key_fields(query_rows, database, referenced, engine=engine)[
                0
            ]
            parts["from_clause"] += (
                f" JOIN {sub_table} ON {sub_table}.{sub_primary} = {table}.{field}"
                f"{sub['from_clause']}"
            )
        else:
            parts["select"].append(f"{table}.{field}")

    return parts


def build_secondary_key_view_sql(
    query_rows: QueryRows, database: str, table: str, *, engine: str = "mysql"
) -> str:
    """Construit la requête CREATE OR REPLACE VIEW ExplicitSecondaryKs_<table>."""
    primary_key_field = _get_primary_key_fields(query_rows, database, table, engine=engine)[0]
    parts = _build_parts(query_rows, database, table, engine=engine)
    select_fields = ", ".join(parts["select"])
    select_prim_fields = ", ".join(parts["select_prim"])
    from_clause = f"{table} {parts['from_clause']}"
    label = "ExplicitSecondaryK"
    if engine == "postgres":
        label = f'"{label}"'  # sans guillemets, PostgreSQL met le nom en minuscules
        select_fields = ", ".join(pg_queries.quote_column(field) for field in parts["select"])
    return (
        f"CREATE OR REPLACE VIEW ExplicitSecondaryKs_{table} AS "
        f"SELECT {table}.{primary_key_field} AS id, "
        f"CONCAT_WS(' ', {select_fields}) AS {label}, "
        f"{select_prim_fields} "
        f"FROM {from_clause}"
    )


def sync_secondary_key_views(
    database: str,
    query_rows: QueryRows,
    execute_sql: ExecuteSQL,
    *,
    engine: str = "mysql",
) -> None:
    """Vérifie le schéma et crée ou met à jour toutes les vues ExplicitSecondaryKs_*."""
    no_sec_sql = (
        pg_queries.tables_without_secondary_key_query()
        if engine == "postgres"
        else _tables_without_secondary_key_query(database)
    )
    misnamed_sql = (
        pg_queries.misnamed_primary_keys_query()
        if engine == "postgres"
        else _misnamed_primary_keys_query(database)
    )
    linked_sql = (
        pg_queries.linked_tables_query() if engine == "postgres" else _linked_tables_query(database)
    )
    leaf_sql = (
        pg_queries.leaf_tables_query() if engine == "postgres" else _leaf_tables_query(database)
    )
    for row in query_rows(no_sec_sql):
        if row:
            logger.warning("init.table_without_secondary_key: %s", row[0])

    for row in query_rows(misnamed_sql):
        if row:
            logger.warning("init.primary_key_misnamed: %s", row[0])

    linked_tables = [row[0] for row in query_rows(linked_sql) if row]
    leaf_tables = [row[0] for row in query_rows(leaf_sql) if row]

    for table in linked_tables + leaf_tables:
        try:
            view_sql = build_secondary_key_view_sql(query_rows, database, table, engine=engine)
            execute_sql(view_sql)
        except Exception:
            logger.exception("init.secondary_key_view_failed: %s", table)

    logger.info("init.done")
