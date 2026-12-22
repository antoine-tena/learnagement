"""Une machine simulée pour les contrôles de `doctor`."""

import shutil
from pathlib import Path

from launcher.doctor.context import DoctorContext
from launcher.doctor.probe import PORT_FREE
from launcher.doctor.shell import CommandResult
from launcher.tests.conftest import ROOT


class FakeMachine:
    """Répond aux commandes par leur préfixe ; une commande inconnue échoue comme une absente."""

    def __init__(self, root: Path, platform: str = "linux") -> None:
        shutil.copytree(
            ROOT / "deploy", root / "deploy", ignore=shutil.ignore_patterns("certs", ".env*")
        )
        self.root = root
        self.platform = platform
        self.installed = {"podman", "uv"}
        self.answers: dict[str, CommandResult] = {
            "podman info": CommandResult(0),
            "podman compose version": CommandResult(0),
        }
        self.port_states: dict[int, str] = {}
        self.commands: list[list[str]] = []

    def answer(self, prefix: str, stdout: str = "", exit_code: int = 0, stderr: str = "") -> None:
        self.answers[prefix] = CommandResult(exit_code, stdout, stderr)

    def run(self, command: list[str]) -> CommandResult:
        self.commands.append(command)
        line = " ".join(command)
        matching = [prefix for prefix in self.answers if line.startswith(prefix)]
        return self.answers[max(matching, key=len)] if matching else CommandResult(127)

    def write_env(self, **variables: str) -> None:
        lines = "".join(f"{key}={value}\n" for key, value in variables.items())
        (self.root / ".env").write_text(lines, encoding="utf-8")

    @property
    def context(self) -> DoctorContext:
        return DoctorContext(
            root=self.root,
            platform=self.platform,
            run=self.run,
            which=lambda name: f"/usr/bin/{name}" if name in self.installed else None,
            probe=lambda port: self.port_states.get(port, PORT_FREE),
        )
