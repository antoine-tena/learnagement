"""Construction des vues ExplicitSecondaryKs_* et point d'entrée init()."""

from typing import Any

import structlog
from sqlalchemy.exc import SQLAlchemyError

from db.connection import get_connection, get_engine

from .introspection import (
    SchemaInfo,
    leaf_tables,
    linked_tables,
    tables_with_primary_key_naming_error,
    tables_without_secondary_key,
)

logger = structlog.get_logger(__name__)


def __build_secondary_key_request(schema: SchemaInfo, table: str) -> dict[str, Any]:
    """Construit récursivement les clauses SELECT et FROM pour une vue ExplicitSecondaryKs."""
    primary_keys_fields = schema.primary_key_fields(table)
    foreign_keys_fields = schema.foreign_keys(table)
    secondary_keys_fields = schema.secondary_key_fields(table)

    q_table = schema.quote(table)
    request_as_dict: dict[str, Any] = {
        "SELECT": [],
        "SELECT_PRIM": [f"{q_table}.{schema.quote(pk)}" for pk in primary_keys_fields],
        "FROM": "",
        "MAINTABLE": table,
    }

    for secondary_key_field in secondary_keys_fields:
        if secondary_key_field in foreign_keys_fields:
            sub_request = __build_secondary_key_request(
                schema, foreign_keys_fields[secondary_key_field]
            )

            request_as_dict["SELECT"].extend(sub_request["SELECT"])
            request_as_dict["SELECT_PRIM"].extend(sub_request["SELECT_PRIM"])

            sub_table = sub_request["MAINTABLE"]
            sub_primary = schema.primary_key_fields(sub_table)[0]
            request_as_dict["FROM"] += (
                f" JOIN {schema.quote(sub_table)}"
                f" ON {schema.quote(sub_table)}.{schema.quote(sub_primary)}"
                f" = {q_table}.{schema.quote(secondary_key_field)}"
                f"{sub_request['FROM']}"
            )
        else:
            request_as_dict["SELECT"].append(f"{q_table}.{schema.quote(secondary_key_field)}")

    return request_as_dict


def build_secondary_key_request(schema: SchemaInfo, table: str) -> str:
    primary_key_field = schema.primary_key_fields(table)[0]
    secondary_key_request_dict = __build_secondary_key_request(schema, table)

    select_fields = ", ".join(secondary_key_request_dict["SELECT"])
    select_prim_fields = ", ".join(secondary_key_request_dict["SELECT_PRIM"])
    from_clause = f"{schema.quote(table)} {secondary_key_request_dict['FROM']}"

    # Nom de vue et alias ExplicitSecondaryK volontairement non quotés :
    # les requêtes de l'API les référencent sans guillemets.
    return f"""
        CREATE OR REPLACE VIEW ExplicitSecondaryKs_{table} AS
        SELECT {schema.quote(table)}.{schema.quote(primary_key_field)} AS id,
               CONCAT_WS(' ', {select_fields}) AS ExplicitSecondaryK,
               {select_prim_fields}
        FROM {from_clause}
    """


def init() -> None:
    engine = get_engine()
    schema = SchemaInfo(engine)

    for table in tables_without_secondary_key(schema):
        logger.warning("init.table_without_secondary_key", table=table)

    for table in tables_with_primary_key_naming_error(schema):
        logger.warning("init.primary_key_misnamed", table=table)

    tables = linked_tables(schema) + leaf_tables(schema)

    for table in tables:
        try:
            query = build_secondary_key_request(schema, table)
            # Une transaction par vue : un échec n'annule pas les autres (PostgreSQL).
            with get_connection() as conn:
                conn.exec_driver_sql(query)
        except SQLAlchemyError, IndexError:
            logger.exception("init.secondary_key_view_failed", table=table)

    logger.info("init.done")
