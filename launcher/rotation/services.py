"""Les services à démarrer le temps du changement, puis à arrêter."""

import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from launcher import compose, db_client, docker
from launcher.env import propagate_env
from launcher.rotation.context import RotationContext
from launcher.rotation.errors import RotationError

POLL_SECONDS = 3


@dataclass(frozen=True)
class Service:
    """`has_healthcheck` : on attend « healthy », sinon que le conteneur tourne."""

    name: str
    container: str
    has_healthcheck: bool = True


def _database_service(context: RotationContext) -> Service:
    if db_client.is_postgres():
        return Service(f"data_postgres_{context.instance}", context.old["POSTGRES_SERVER"])
    return Service(f"data_mysql_{context.instance}", context.old["MYSQL_SERVER"])


def needed_services(context: RotationContext) -> list[Service]:
    instance = context.instance
    services = [_database_service(context)]
    if "data_mysql_backup" in context.containers and not db_client.is_postgres():
        backup = f"data_mysql_backup_{instance}"
        services.append(Service(backup, f"learnagement_{backup}", has_healthcheck=False))
    if "keycloak" in context.containers:
        keycloak = f"learnagement_keycloak_{instance}"
        services.append(Service(f"auth_keycloak_{instance}", keycloak))
    if "glitchtip_postgres" in context.containers:
        glitchtip = f"glitchtip_postgres_{instance}"
        services.append(Service(glitchtip, f"learnagement_{glitchtip}"))
    return services


def running_containers(context: RotationContext) -> list[str]:
    listing = context.run(
        [*context.engine, "ps", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [
        name
        for name in listing.stdout.split()
        if name.endswith(f"_{context.instance}")
        and name.startswith(("learnagement_", "socket_proxy_"))
    ]


def require_stopped(context: RotationContext) -> None:
    running = running_containers(context)
    if running:
        raise RotationError(
            f"L'instance tourne ({', '.join(running)}) : arrêtez-la d'abord "
            "(uv run python Learnagement.py stop, ou Ctrl+C là où elle a été lancée). "
            "Rien n'est changé."
        )


def _is_ready(context: RotationContext, service: Service) -> bool:
    field = "{{.State.Health.Status}}" if service.has_healthcheck else "{{.State.Running}}"
    command = [*context.engine, "inspect", "--format", field, service.container]
    answer = context.run(command, capture_output=True, text=True, check=False)
    return answer.stdout.strip() == ("healthy" if service.has_healthcheck else "true")


def wait_ready(context: RotationContext, service: Service) -> None:
    deadline = time.monotonic() + compose.ready_timeout()
    while not _is_ready(context, service):
        if time.monotonic() > deadline:
            raise RotationError(f"{service.container} n'est pas prêt : voir ses journaux.")
        time.sleep(POLL_SECONDS)


@contextmanager
def services_up(context: RotationContext) -> Iterator[None]:
    """Démarre les seuls services dont un secret change, puis les arrête."""
    propagate_env()
    compose.write_compose_file(context.containers)
    os.environ.setdefault("COMPOSE_MENU", "false")
    services = needed_services(context)
    try:
        docker.compose_up(["-d", *(service.name for service in services)])
        for service in services:
            wait_ready(context, service)
        yield
    finally:
        docker.compose_down()
