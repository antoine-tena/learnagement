"""Les commandes docker et compose, lues dans DOCKER_COMMAND et DOCKER_COMPOSE_COMMAND.

À `auto` (le défaut), le lanceur prend podman s'il est installé, sinon docker, et sa compose
(`<moteur> compose`).
"""

import logging
import os
import shlex
import shutil
import signal
import stat
import subprocess
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from launcher.config import GREEN, NC

logger = logging.getLogger(__name__)

DOCKER_DIR = Path("deploy")
COMPOSE_FILE = DOCKER_DIR / "compose.yaml"


AUTO = "auto"
DOCKER_SOCKET = "/var/run/docker.sock"
UNIX_SCHEME = "unix://"
PODMAN_SOCKET_FORMAT = "{{.Host.RemoteSocket.Path}} {{.Host.RemoteSocket.Exists}}"
PODMAN_SOCKET_HINT = "systemctl --user enable --now podman.socket"
# Les moteurs essayés par `auto`, dans l'ordre
ENGINES = ("podman", "docker")


class NoContainerEngineError(RuntimeError):
    """Ni podman ni docker n'est installé."""


class ContainerSocketError(RuntimeError):
    """Le socket du moteur, que Traefik lit par son proxy, n'existe pas."""


def detect_engine() -> str:
    """Le premier moteur de conteneurs installé : podman, sinon docker."""
    for engine in ENGINES:
        if shutil.which(engine):
            return engine
    raise NoContainerEngineError("Ni podman ni docker : installez l'un des deux (README).")


def _configured(key: str) -> str:
    return os.environ.get(key, "").strip() or AUTO


def docker_command() -> list[str]:
    configured = _configured("DOCKER_COMMAND")
    return [detect_engine()] if configured == AUTO else configured.split()


def compose_command() -> list[str]:
    configured = _configured("DOCKER_COMPOSE_COMMAND")
    return [*docker_command(), "compose"] if configured == AUTO else configured.split()


def parse_docker_options(options: str | None) -> list[str]:
    """Transforme l'option --docker_option (`-d --build`) en arguments de commande."""
    return shlex.split(options) if options else []


def compose_up(options: list[str]) -> None:
    logger.info("%sRun Docker%s", GREEN, NC)
    # COMPOSE_MENU=false : sans le menu interactif de compose, qui dérègle le terminal
    env = {**os.environ, "COMPOSE_MENU": "false"}
    subprocess.run([*compose_command(), "up", *options], cwd=DOCKER_DIR, env=env, check=True)


@contextmanager
def ignore_interrupts() -> Iterator[None]:
    """Ignore Ctrl-C, ici et dans les commandes lancées : `uv run` relaie au lanceur celui du
    terminal, qui arrive donc deux fois et couperait l'arrêt des conteneurs."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


def compose_down() -> None:
    logger.info("%sStop App%s", GREEN, NC)
    with ignore_interrupts():
        subprocess.run([*compose_command(), "down"], cwd=DOCKER_DIR, check=True)
    logger.info("%sApp stopped%s", GREEN, NC)


def is_compose_running(project_name: str) -> bool:
    """Dit si un conteneur du projet compose tourne ; False si le moteur ne sait pas répondre.

    Le moteur est interrogé par le libellé que posent les deux composes : `podman-compose` n'a
    pas de commande `ls`.
    """
    label = f"label=com.docker.compose.project={project_name}"
    try:
        result = subprocess.run(
            [*docker_command(), "ps", "--quiet", "--filter", label],
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError, FileNotFoundError:
        return False
    return bool(result.stdout.strip())


def is_podman(executable: str) -> bool:
    return Path(executable).name == "podman"


def _podman_socket(executable: str) -> str:
    """Le chemin réel du socket de podman, donné par `podman info` : il dépend de l'utilisateur."""
    result = subprocess.run(
        [executable, "info", "--format", PODMAN_SOCKET_FORMAT],
        capture_output=True,
        text=True,
        check=True,
    )
    path, _, exists = result.stdout.strip().rpartition(" ")
    path = path.removeprefix(UNIX_SCHEME)
    if not path or exists != "true":
        raise ContainerSocketError(
            f"Le socket de podman est absent ({path or 'chemin inconnu'}) : {PODMAN_SOCKET_HINT}"
        )
    sock_path = Path(path)
    if sock_path.exists() and not stat.S_ISSOCK(sock_path.lstat().st_mode):
        raise ContainerSocketError(
            f"Le chemin du socket de podman ({path}) n'est pas un socket Unix "
            f"(supprimez-le s'il s'agit d'un dossier vide, puis : {PODMAN_SOCKET_HINT})"
        )
    return path


def engine_socket_path() -> str:
    """Le socket du moteur, monté en lecture seule dans le proxy que Traefik interroge."""
    executable = docker_command()[0]
    if is_podman(executable):
        return _podman_socket(executable)
    host = os.environ.get("DOCKER_HOST", "")
    return host.removeprefix(UNIX_SCHEME) if host.startswith(UNIX_SCHEME) else DOCKER_SOCKET
