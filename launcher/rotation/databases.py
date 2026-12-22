"""Les bases dont les mots de passe changent : MySQL ou PostgreSQL, et celle de GlitchTip."""

from collections.abc import Callable

from launcher import db_client
from launcher.rotation import mysql, postgres
from launcher.rotation.catalog import GLITCHTIP_DB_KEY
from launcher.rotation.context import RotationContext
from launcher.rotation.steps import Step


def database_query(context: RotationContext) -> Callable[[str], str]:
    """Du SQL en administrateur dans la base de l'application."""
    if db_client.is_postgres():
        server = postgres.application_server(context)
        return lambda sql: postgres.query(context, server, sql)
    return lambda sql: mysql.query(context, sql)


def database_steps(context: RotationContext) -> list[Step]:
    steps = []
    if "glitchtip_postgres" in context.containers and GLITCHTIP_DB_KEY in context.new:
        server = postgres.glitchtip_server(context)
        steps.append(postgres.postgres_step(context, server, "base de GlitchTip"))
    if db_client.is_postgres():
        server = postgres.application_server(context)
        steps.append(postgres.postgres_step(context, server, "comptes PostgreSQL"))
    else:
        steps.append(mysql.mysql_step(context))
    return steps
