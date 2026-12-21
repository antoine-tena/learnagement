"""`lab run` : lancer l'API, le web et les projets sur `https://<nom>.localhost`, le temps
d'un essai, avec les données fictives.

Les réglages de l'essai (Traefik en mode `local`, domaine `localhost`, ports que le moteur peut
ouvrir) ne sont écrits dans `.env` que pour sa durée : le web les lit dans son `.env.web`, puis
l'instance de développement retrouve les siens.
"""

import asyncio
import os
from collections.abc import Callable, Coroutine, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import click
import dotenv

from launcher import compose, db, docker, instance, traefik
from launcher.config import PROD_ENV
from launcher.env import ENV_FILE, load_env, load_env_file, propagate_env, save_env_file
from launcher.fake_data import DEFAULT_SEED, FakeDataSize
from launcher.fake_data.install import write_fake_data
from launcher.local_cert import generate_traefik_local_cert
from launcher.projects import find_project

LAB_CONTAINERS = ["socket_proxy", "traefik", "data_mysql", "flyway", "backend", "web"]
LAB_DOMAIN = "localhost"
# Les ports que Traefik ouvre quand ceux de .env sont réservés à root (ceux de `e2e`)
FALLBACK_PORTS = {"TRAEFIK_HTTP_PORT": "18080", "TRAEFIK_HTTPS_PORT": "18443"}
DEFAULT_PORTS = {"TRAEFIK_HTTP_PORT": "80", "TRAEFIK_HTTPS_PORT": "443"}
PORT_FLOOR_SYSCTL = Path("/proc/sys/net/ipv4/ip_unprivileged_port_start")

type InstanceRunner = Callable[[list[str]], Coroutine[Any, Any, None]]


def lab_env_overrides(env_vars: dict[str, str], port_floor: int) -> dict[str, str]:
    """Ce que l'essai change dans `.env` ; un réglage déjà choisi est gardé."""
    overrides: dict[str, str] = {}
    mode = env_vars.get("TRAEFIK_MODE", "").strip().lower()
    if mode in ("", traefik.MODE_NONE):
        overrides["TRAEFIK_MODE"] = traefik.MODE_LOCAL
    if not env_vars.get("DOMAIN"):
        overrides["DOMAIN"] = LAB_DOMAIN
    for key, fallback in FALLBACK_PORTS.items():
        if int(env_vars.get(key) or DEFAULT_PORTS[key]) < port_floor:
            overrides[key] = fallback
    return overrides


def unprivileged_port_floor(executable: str, user_id: int, sysctl: Path = PORT_FLOOR_SYSCTL) -> int:
    """Le premier port que podman sans root peut ouvrir ; 0 quand rien n'est réservé."""
    if user_id == 0 or not docker.is_podman(executable) or not sysctl.is_file():
        return 0
    return int(sysctl.read_text(encoding="utf-8").strip())


def refuse_unsafe_instance(env_vars: dict[str, str], is_running: bool) -> None:
    """`lab run` écrit des données fictives et arrête les conteneurs en partant."""
    if env_vars.get("ENV") == PROD_ENV:
        raise click.ClickException(
            "`lab run` ne tourne jamais sur une instance de production : "
            "utilisez un autre dossier de travail."
        )
    if is_running:
        raise click.ClickException(
            "Une instance tourne déjà : arrêtez-la (`python Learnagement.py stop`) puis relancez."
        )


def _restore_environ(previous: dict[str, str | None]) -> None:
    for key, value in previous.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


@contextmanager
def temporary_env(overrides: dict[str, str]) -> Iterator[None]:
    """`.env`, ses copies et l'environnement avec ces valeurs, puis tels qu'ils étaient."""
    original = ENV_FILE.read_text(encoding="utf-8")
    previous = {key: os.environ.get(key) for key in overrides}
    try:
        save_env_file(load_env_file(ENV_FILE) | overrides, ENV_FILE)
        propagate_env()
        os.environ.update(overrides)
        yield
    finally:
        ENV_FILE.write_text(original, encoding="utf-8")
        _restore_environ(previous)
        propagate_env()


def _web_url(env_vars: dict[str, str]) -> str:
    port = env_vars.get("TRAEFIK_HTTPS_PORT") or DEFAULT_PORTS["TRAEFIK_HTTPS_PORT"]
    suffix = "" if port == DEFAULT_PORTS["TRAEFIK_HTTPS_PORT"] else f":{port}"
    subdomain = env_vars.get("FRONT_PHP_SUBDOMAIN") or "www"
    return f"https://{subdomain}.{env_vars.get('DOMAIN') or LAB_DOMAIN}{suffix}"


def _serve(run_instance: InstanceRunner) -> None:
    if not any(db.DATA_DIR.glob("*.sql")):
        write_fake_data(db.DATA_DIR, FakeDataSize.SMALL, DEFAULT_SEED)
    db.prepare_init_files()
    db.prepare_initial_data()
    if traefik.resolve_mode(dict(os.environ), LAB_CONTAINERS) == traefik.MODE_LOCAL:
        generate_traefik_local_cert()
    compose.write_compose_file(LAB_CONTAINERS)
    try:
        asyncio.run(db.migrate_and_seed())
        asyncio.run(run_instance([]))
    finally:
        docker.compose_down()


def run_lab_project(name: str, run_instance: InstanceRunner) -> None:
    """Lance l'instance d'essai du projet `name` jusqu'à Ctrl-C."""
    if find_project(name) is None:
        raise click.ClickException(f"Projet `{name}` introuvable dans `lab/` ou `app/projects/`.")
    dotenv.load_dotenv()
    refuse_unsafe_instance(dict(os.environ), instance.is_running())
    load_env("dev")
    env_vars = load_env_file(ENV_FILE)
    refuse_unsafe_instance(env_vars, is_running=False)
    port_floor = unprivileged_port_floor(docker.docker_command()[0], os.geteuid())
    overrides = lab_env_overrides(env_vars, port_floor)
    with temporary_env(overrides):
        web_url = _web_url(env_vars | overrides)
        click.echo(f"Ouvrez {web_url}, connectez-vous, puis le projet `{name}` dans le menu.")
        _serve(run_instance)
