"""Les fichiers d'environnement : sauvegarde de l'ancien, reprise, et nouvelles valeurs."""

import os
import re
import stat
from datetime import UTC, datetime
from pathlib import Path

from launcher.env import ENV_FILE, propagate_env
from launcher.env_propagation import parse_dotenv
from launcher.rotation.context import RotationContext
from launcher.rotation.steps import Step
from launcher.secrets_state import (
    BACKUP_FILE_PREFIX,
    PENDING_FILE_NAME,
    ROTATED_AT_KEY,
    now_stamp,
)

OWNER_ONLY_MODE = 0o600
BACKUP_NOTE = "ROTATION_BACKUP"
NOTE_PREFIX = "ROTATION_"
_LINE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*?)(\r?\n?)$")


def rewrite(content: str, changes: dict[str, tuple[str, str]]) -> str:
    """Remplace `KEY=avant` par `KEY=après` ; le reste du fichier ne bouge pas."""

    def rewritten(line: str) -> str:
        match = _LINE.match(line)
        if not match or match[1] not in changes:
            return line
        before, after = changes[match[1]]
        written = match[2].strip().strip("\"'")
        return f"{match[1]}={after}{match[3]}" if written == before else line

    return "".join(rewritten(line) for line in content.splitlines(keepends=True))


def write_private(path: Path, content: bytes, mode: int = OWNER_ONLY_MODE) -> None:
    """Écrit d'un coup, lisible par le seul propriétaire tant que `mode` ne dit pas plus."""
    part = path.with_name(f"{path.name}.rotation-tmp")
    part.unlink(missing_ok=True)
    descriptor = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, OWNER_ONLY_MODE)
    with os.fdopen(descriptor, "wb") as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
    part.chmod(mode)
    part.replace(path)


def backup_env(root: Path) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    backup = root / f"{BACKUP_FILE_PREFIX}{stamp}"
    write_private(backup, (root / ENV_FILE).read_bytes())
    return backup


def write_pending(context: RotationContext) -> None:
    """Les nouvelles valeurs et l'état à rendre, sur le disque avant le premier changement."""
    entries = context.new | context.notes
    content = "".join(f"{key}={value}\n" for key, value in entries.items())
    write_private(context.root / PENDING_FILE_NAME, content.encode("utf-8"))


def read_pending(root: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Les nouvelles valeurs et les notes d'une rotation interrompue."""
    entries = parse_dotenv(root / PENDING_FILE_NAME)
    notes = {key: value for key, value in entries.items() if key.startswith(NOTE_PREFIX)}
    return {key: value for key, value in entries.items() if key not in notes}, notes


def _other_env_files(root: Path) -> list[Path]:
    """Les réponses de génération et les valeurs par environnement, qui reprennent des secrets."""
    return [root / ".env.default", *sorted(root.glob(".env_*.env"))]


def _replace_in(path: Path, changes: dict[str, tuple[str, str]]) -> None:
    content = path.read_bytes().decode("utf-8")
    written = rewrite(content, changes)
    if written != content:
        write_private(path, written.encode("utf-8"), stat.S_IMODE(path.stat().st_mode))


def _new_env_content(context: RotationContext) -> bytes:
    changes = {key: (context.old.get(key, ""), value) for key, value in context.new.items()}
    content = rewrite((context.root / ENV_FILE).read_bytes().decode("utf-8"), changes)
    lines = [
        line
        for line in content.splitlines(keepends=True)
        if not line.startswith(f"{ROTATED_AT_KEY}=")
    ]
    separator = "" if not lines or lines[-1].endswith("\n") else "\n"
    return f"{''.join(lines)}{separator}{ROTATED_AT_KEY}={now_stamp()}\n".encode()


def _apply(context: RotationContext) -> None:
    env_path = context.root / ENV_FILE
    mode = stat.S_IMODE(env_path.stat().st_mode)
    write_private(env_path, _new_env_content(context), mode)
    changes = {key: (context.old.get(key, ""), value) for key, value in context.new.items()}
    for path in _other_env_files(context.root):
        if path.is_file():
            _replace_in(path, changes)
    propagate_env()


def _revert(context: RotationContext) -> None:
    env_path = context.root / ENV_FILE
    backup = context.root / context.notes[BACKUP_NOTE]
    write_private(env_path, backup.read_bytes(), stat.S_IMODE(env_path.stat().st_mode))
    changes = {key: (value, context.old.get(key, "")) for key, value in context.new.items()}
    for path in _other_env_files(context.root):
        if path.is_file():
            _replace_in(path, changes)
    propagate_env()


def files_step(context: RotationContext) -> Step:
    return Step(
        ".env et ses copies",
        apply=lambda: _apply(context),
        revert=lambda: _revert(context),
    )
