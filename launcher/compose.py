"""Le fichier compose.yaml de l'instance, assemblé depuis les fragments, et son état."""

import asyncio
import json
import logging
import os
import re
from pathlib import Path

from launcher import traefik
from launcher.compose_tags import filter_lines
from launcher.config import COMPOSE_FRAGMENTS, GREEN, NC, PROD_ENV
from launcher.docker import (
    COMPOSE_FILE,
    DOCKER_DIR,
    compose_command,
    docker_command,
    engine_socket_path,
    is_podman,
)
from launcher.project_compose import inject_projects
from launcher.projects import ProjectManifest, discover_projects

logger = logging.getLogger(__name__)

FRAGMENTS_DIR = DOCKER_DIR / "compose"
# Les variables remplacées dans le fichier ; les autres (mots de passe) sont lues par compose
# dans deploy/.env au lancement, pour ne pas les écrire en clair.
COMPOSE_VARIABLES = (
    "INSTANCE_PROTOCOL",
    "INSTANCE_NAME",
    "INSTANCE_HOST",
    "ENV",
    "IMAGE_TARGET",
    "PHPMYADMIN_PORT",
    "PHPMYADMIN_DOCKER_PORT",
    "BACKEND_PYTHON_PORT",
    "BACKEND_PYTHON_DOCKER_PORT",
    "FRONT_PHP_PORT",
    "FRONT_PHP_DOCKER_PORT",
    "FRONT_PHP_PROTOCOL",
    "FRONT_PHP_SUBDOMAIN",
    "FRONT_DASH_PORT",
    "FRONT_DASH_DOCKER_PORT",
    "FRONT_DASH_PROTOCOL",
    "FRONT_DASH_SUBDOMAIN",
    "ASSISTANT_PORT",
    "ASSISTANT_DOCKER_PORT",
    "AI_SERVICE_PORT",
    "AI_SERVICE_DOCKER_PORT",
    "FRONT_NEXTAUTH_PORT",
    "FRONT_NEXTAUTH_DOCKER_PORT",
    "KEYCLOAK_PORT",
    "KEYCLOAK_DOCKER_PORT",
    "SSL_INTERNAL_DIR",
    "SSL_EXTERNAL_DIR",
    "DOCKER_SSL_INTERNAL_DIR",
    "DOCKER_SSL_EXTERNAL_DIR",
    "USERNS_MODE",
    "DOMAIN",
    "ACME_EMAIL",
    "TRAEFIK_API_PORT",
    "TRAEFIK_HTTP_PORT",
    "TRAEFIK_HTTPS_PORT",
    "TRAEFIK_FRONT_IP",
    "FRONT_SUBNET",
    "FRONT_IP_RANGE",
    "DOCKER_SOCKET_PATH",
    "GLITCHTIP_PORT",
)
# Ce qu'un .env d'avant Traefik ne dit pas
COMPOSE_DEFAULTS = {
    "DOMAIN": "localhost",
    "INSTANCE_HOST": "localhost",
    "ACME_EMAIL": "",
    "TRAEFIK_API_PORT": "8080",
    "TRAEFIK_HTTP_PORT": "80",
    "TRAEFIK_HTTPS_PORT": "443",
    "TRAEFIK_FRONT_IP": traefik.DEFAULT_FRONT_IP,
    "FRONT_SUBNET": traefik.DEFAULT_FRONT_SUBNET,
    "FRONT_PHP_SUBDOMAIN": "www",
    "FRONT_DASH_SUBDOMAIN": "dash",
    "GLITCHTIP_PORT": "8090",
    "KEYCLOAK_PORT": "8082",
    "KEYCLOAK_DOCKER_PORT": "8080",
    "AI_SERVICE_PORT": "45000",
    "AI_SERVICE_DOCKER_PORT": "8000",
    "DB_ENGINE": "mysql",
    "POSTGRES_PORT": "5432",
}
# Sous podman sans root, keep-id fait de l'utilisateur de la machine celui du conteneur : un
# conteneur non root écrit alors dans le code monté (node_modules du front). docker : host.
USERNS_MODE_PODMAN = "keep-id"
USERNS_MODE_DOCKER = "host"
# Le premier démarrage installe les dépendances : les sondes s'accordent 5 minutes par défaut,
# DOCKER_STARTING_TIMEOUT les change.
READY_TIMEOUT_SECONDS = 300
# podman ps n'a pas de clé Health : la santé est à la fin de Status, « Up 3 minutes (healthy) »
HEALTH_IN_STATUS = re.compile(r"\((healthy|unhealthy|starting)\)")
VARIABLE = re.compile(r"\$\{([A-Z0-9_]+)\}")
STAGING_TAG = "staging"


def _is_true(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes", "on")


def active_containers(containers: list[str], mode: str, db_engine: str = "mysql") -> list[str]:
    """Les conteneurs de l'instance : filtre Traefik en mode `none` et adapte le moteur DB."""
    selected = list(containers)
    if db_engine == "postgres":
        selected = [
            "data_postgres" if c == "data_mysql" else c for c in selected if c != "phpmyadmin"
        ]
    if mode != traefik.MODE_NONE:
        return selected
    return [container for container in selected if container not in traefik.SERVICES]


def compose_tags(containers: list[str], variables: dict[str, str], mode: str) -> set[str]:
    """Les étiquettes actives des fragments : environnement, moteur, Traefik, conteneurs."""
    tags = {"prod" if variables["ENV"] == PROD_ENV else "dev", *containers}
    # USERNS_MODE dit le moteur : keep-id pour podman, host pour docker
    tags.add("podman" if variables["USERNS_MODE"] == USERNS_MODE_PODMAN else "docker")
    if mode != traefik.MODE_NONE:
        tags.update({"traefik", mode})
        if traefik.uses_local_tls(variables, containers):
            tags.add("local-tls")
        elif mode == traefik.MODE_DOMAIN:
            tags.add("acme")
    if _is_true(variables.get("ACME_STAGING", "")):
        tags.add(STAGING_TAG)
    if _is_true(variables.get("OLLAMA_GPU", "")):
        tags.add("gpu")
    return tags


def substitute(content: str, variables: dict[str, str]) -> str:
    """Remplace les variables de COMPOSE_VARIABLES ; les autres restent à compose."""

    def replacement(match: re.Match[str]) -> str:
        name = match[1]
        return variables[name] if name in COMPOSE_VARIABLES else match[0]

    return VARIABLE.sub(replacement, content)


def render_compose(
    containers: list[str],
    variables: dict[str, str],
    projects: list[ProjectManifest] | None = None,
) -> str:
    """Le contenu de compose.yaml pour ces conteneurs."""
    values = {**COMPOSE_DEFAULTS, **variables}
    mode = traefik.resolve_mode(values, containers)
    db_engine = values.get("DB_ENGINE", "mysql").strip().lower()
    active = active_containers(containers, mode, db_engine=db_engine)
    traefik.validate(values, active, mode)
    values["IMAGE_TARGET"] = "prod" if values["ENV"] == PROD_ENV else "dev"
    values.setdefault("FRONT_DASH_PROTOCOL", values.get("FRONT_PHP_PROTOCOL", "http"))
    if mode != traefik.MODE_NONE:
        values["FRONT_IP_RANGE"] = traefik.front_ip_range(values)
    fragments = [
        FRAGMENTS_DIR / "_head.yml",
        *(Path(COMPOSE_FRAGMENTS[container]) for container in active),
        FRAGMENTS_DIR / "_tail.yml",
    ]
    content = "".join(fragment.read_text(encoding="utf-8") for fragment in fragments)
    tags = compose_tags(active, values, mode)
    rendered = substitute(filter_lines(content, tags), values)
    active_projects = discover_projects(values["ENV"]) if projects is None else projects
    return inject_projects(rendered, active_projects, values, mode)


def userns_mode(docker_executable: str) -> str:
    """Le mode d'espace de noms des utilisateurs selon l'outil : podman ou docker."""
    return USERNS_MODE_PODMAN if is_podman(docker_executable) else USERNS_MODE_DOCKER


def write_compose_file(containers: list[str]) -> None:
    """Écrit compose.yaml, à chaque lancement, pour les conteneurs de l'environnement."""
    logger.info("%sDocker configuration%s", GREEN, NC)
    variables = {**os.environ, "USERNS_MODE": userns_mode(docker_command()[0])}
    mode = traefik.resolve_mode({**COMPOSE_DEFAULTS, **variables}, containers, warn=True)
    if mode != traefik.MODE_NONE:
        variables["DOCKER_SOCKET_PATH"] = engine_socket_path()
    COMPOSE_FILE.write_text(render_compose(containers, variables), encoding="utf-8")


def container_health(container: dict[str, object]) -> str:
    """La santé : clé Health, ou à défaut entre parenthèses dans Status (podman)."""
    health = container.get("Health")
    if health:
        return str(health)
    match = HEALTH_IN_STATUS.search(str(container.get("Status", "")))
    return match.group(1) if match else ""


def _is_ready(container: dict[str, object]) -> bool:
    """Un conteneur lancé et en bonne santé, ou un conteneur ponctuel terminé sans erreur."""
    if container.get("State") == "exited":
        return container.get("ExitCode") == 0
    return container.get("State") == "running" and container_health(container) in ("", "healthy")


def parse_compose_ps(output: str) -> list[dict[str, object]]:
    """Les conteneurs de `compose ps --format json` : un tableau (podman), ou un objet par ligne."""
    try:
        parsed = json.loads(output) if output.strip() else []
        return parsed if isinstance(parsed, list) else [parsed]
    except json.JSONDecodeError:
        return [json.loads(line) for line in output.splitlines() if line.strip()]


def compose_ps_command(is_podman: bool) -> list[str]:
    """`compose ps` en JSON, arrêtés compris : podman-compose les liste sans --all, qu'il refuse."""
    all_flag = [] if is_podman else ["--all"]
    project = os.environ["COMPOSE_PROJECT_NAME"]
    return [*compose_command(), "-p", project, "ps", *all_flag, "--format", "json"]


def ready_timeout() -> int:
    """Les secondes d'attente : DOCKER_STARTING_TIMEOUT, ou 5 minutes."""
    configured = os.environ.get("DOCKER_STARTING_TIMEOUT", "").strip()
    return int(configured) if configured.isdigit() else READY_TIMEOUT_SECONDS


async def wait_for_all_ready(timeout: int | None = None, poll_interval: int = 3) -> None:
    """Attend que tous les conteneurs du projet soient prêts."""
    timeout = ready_timeout() if timeout is None else timeout
    command = compose_ps_command(userns_mode(docker_command()[0]) == USERNS_MODE_PODMAN)
    elapsed = 0
    while elapsed < timeout:
        # podman-compose ne trouve le projet qu'à côté de son compose.yaml
        process = await asyncio.create_subprocess_exec(
            *command, cwd=DOCKER_DIR, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await process.communicate()
        containers = parse_compose_ps(stdout.decode())
        if containers and all(_is_ready(container) for container in containers):
            return
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval
    raise TimeoutError(f"Tous les conteneurs ne sont pas prêts après {timeout}s")
