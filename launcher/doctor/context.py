"""La machine et l'instance telles que les contrôles les voient ; les tests les simulent."""

import os
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from launcher.config import PROD_ENV
from launcher.doctor.probe import probe_port
from launcher.doctor.shell import CommandResult, run_command
from launcher.env_propagation import parse_dotenv

DEFAULT_ENV = "dev"
ENGINES = ("podman", "docker")


def _read_env(path: Path) -> dict[str, str]:
    try:
        return parse_dotenv(path)
    except OSError:
        return {}


@dataclass
class DoctorContext:
    """`root` : le dépôt ; `platform` : la valeur de `sys.platform`."""

    root: Path = field(default_factory=Path.cwd)
    platform: str = sys.platform
    run: Callable[[list[str]], CommandResult] = run_command
    which: Callable[[str], str | None] = shutil.which
    probe: Callable[[int], str] = probe_port

    @property
    def env_path(self) -> Path:
        return self.root / ".env"

    @property
    def env_file(self) -> dict[str, str]:
        """Le `.env` de l'instance, vide s'il n'existe pas."""
        return _read_env(self.env_path)

    @property
    def env_name(self) -> str:
        return self.env_file.get("ENV") or DEFAULT_ENV

    @property
    def instance_name(self) -> str:
        return self.env_file.get("INSTANCE_NAME") or self.env_name

    def templates(self) -> dict[str, str]:
        """Le squelette puis les valeurs de l'environnement, sans les réponses à demander."""
        variables: dict[str, str] = {}
        for name in ("env.skeleton", f"env.{self.env_name}"):
            variables |= _read_env(self.root / "deploy" / name)
        return {key: value for key, value in variables.items() if key != value}

    @property
    def settings(self) -> dict[str, str]:
        """Ce que le lanceur lirait : les modèles, puis le `.env`, puis le shell."""
        chosen = {
            key: os.environ[key]
            for key in ("DOCKER_COMMAND", "DOCKER_COMPOSE_COMMAND")
            if os.environ.get(key)
        }
        return {**self.templates(), **self.env_file, **chosen}

    @property
    def engine_command(self) -> list[str]:
        """La commande du moteur (podman sinon docker), vide s'il n'est pas installé."""
        configured = self.settings.get("DOCKER_COMMAND", "").strip()
        if configured and configured != "auto":
            command = configured.split()
            return command if self.which(command[0]) else []
        return next(([engine] for engine in ENGINES if self.which(engine)), [])

    @cached_property
    def engine_answers(self) -> bool:
        """Faux quand le moteur manque ou est arrêté : on n'attend pas ses autres commandes."""
        command = self.engine_command
        return bool(command) and self.run([*command, "info"]).is_success

    @property
    def is_podman(self) -> bool:
        command = self.engine_command
        return bool(command) and Path(command[0]).stem == "podman"

    @property
    def is_prod(self) -> bool:
        return self.env_name == PROD_ENV
