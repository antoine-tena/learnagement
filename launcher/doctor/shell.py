"""Les commandes de la machine, lues sans jamais lever : une commande absente ne répond pas."""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass

COMMAND_TIMEOUT_SECONDS = 20


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    stdout: str = ""
    stderr: str = ""

    @property
    def is_success(self) -> bool:
        return self.exit_code == 0


def run_command(command: Sequence[str]) -> CommandResult:
    """Le résultat de `command` ; code 127 si elle manque, 124 si elle ne répond pas."""
    try:
        completed = subprocess.run(
            list(command),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except OSError:
        return CommandResult(127)
    except subprocess.TimeoutExpired:
        return CommandResult(124)
    return CommandResult(completed.returncode, completed.stdout, completed.stderr)
