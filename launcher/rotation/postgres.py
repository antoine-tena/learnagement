"""Les rôles PostgreSQL (l'application, ou GlitchTip), changés en une transaction."""

from dataclasses import dataclass

from launcher.rotation.context import RotationContext
from launcher.rotation.errors import RotationError
from launcher.rotation.execute import exec_in
from launcher.rotation.steps import Step


@dataclass(frozen=True)
class PostgresServer:
    """`password_keys` : chaque rôle et la variable de son mot de passe."""

    container: str
    admin: str
    database: str
    password_keys: dict[str, str]


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _psql(database: str, login: str) -> list[str]:
    return ["psql", "-U", login, "-d", database, "-v", "ON_ERROR_STOP=1", "-q", "-t", "-A"]


def query(context: RotationContext, server: PostgresServer, sql: str) -> str:
    """En administrateur, par la socket du conteneur, où PostgreSQL ne demande rien."""
    command = _psql(server.database, server.admin)
    return exec_in(context, server.container, command, stdin=sql)


def set_passwords(context: RotationContext, server: PostgresServer, is_new: bool) -> None:
    names = ", ".join(_literal(role) for role in server.password_keys)
    listing = f"SELECT rolname FROM pg_roles WHERE rolname IN ({names});"
    existing = query(context, server, listing).split()
    changes = "".join(
        f'ALTER ROLE "{role}" WITH PASSWORD '
        f"{_literal(context.target(server.password_keys[role], is_new))};\n"
        for role in existing
    )
    query(context, server, f"BEGIN;\n{changes}COMMIT;\n")


def require_logins(context: RotationContext, server: PostgresServer, is_new: bool) -> None:
    """Par le réseau (`-h <conteneur>`), où le mot de passe est vraiment demandé."""
    for role, key in server.password_keys.items():
        command = [*_psql(server.database, role), "-h", server.container, "-w"]
        password = {"PGPASSWORD": context.target(key, is_new)}
        try:
            exec_in(context, server.container, command, env=password, stdin="SELECT 1;")
        except RotationError as error:
            which = "Le nouveau" if is_new else "L'ancien"
            raise RotationError(f"{which} mot de passe de {key} n'ouvre pas la base.") from error


def postgres_step(context: RotationContext, server: PostgresServer, label: str) -> Step:
    return Step(
        label,
        apply=lambda: set_passwords(context, server, is_new=True),
        revert=lambda: set_passwords(context, server, is_new=False),
        check=lambda: require_logins(context, server, is_new=False),
        verify=lambda: require_logins(context, server, is_new=True),
    )


def application_server(context: RotationContext) -> PostgresServer:
    """La base de l'application quand `DB_ENGINE=postgres`."""
    keys = {context.old["POSTGRES_USER"]: "POSTGRES_PASSWORD"}
    if "POSTGRES_API_PASSWORD" in context.new:
        keys[context.old["POSTGRES_API_USER"]] = "POSTGRES_API_PASSWORD"
    return PostgresServer(
        context.old["POSTGRES_SERVER"],
        context.old["POSTGRES_USER"],
        context.old["POSTGRES_DB"],
        {role: key for role, key in keys.items() if key in context.new},
    )


def glitchtip_server(context: RotationContext) -> PostgresServer:
    container = f"learnagement_glitchtip_postgres_{context.instance}"
    keys = {"glitchtip": "GLITCHTIP_DB_PASSWORD"}
    return PostgresServer(container, "glitchtip", "glitchtip", keys)
