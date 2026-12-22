"""La clé des sauvegardes : une nouvelle s'ajoute au dépôt, l'ancienne reste utilisable."""

import json
from pathlib import Path

from launcher.rotation.catalog import BACKUP_KEY
from launcher.rotation.context import RotationContext
from launcher.rotation.execute import exec_in
from launcher.rotation.steps import Step

KEYS_SCRIPT_PATH = Path(__file__).with_name("restic_keys.sh")


def _keys(context: RotationContext, *arguments: str) -> str:
    script = KEYS_SCRIPT_PATH.read_text(encoding="utf-8")
    container = f"learnagement_data_mysql_backup_{context.instance}"
    passwords = f"{context.old[BACKUP_KEY]}\n{context.new[BACKUP_KEY]}\n"
    command = ["/bin/bash", "-c", script, "keys", *arguments]
    return exec_in(context, container, command, stdin=passwords)


def _remove_new_key(context: RotationContext) -> None:
    """Retire la clé qu'ouvre le nouveau mot de passe, s'il en ouvre une."""
    listing = _keys(context, "current").strip()
    for key in json.loads(listing) if listing else []:
        if key.get("current"):
            _keys(context, "remove", key["id"])


def restic_step(context: RotationContext) -> Step:
    return Step(
        "clé du dépôt des sauvegardes",
        apply=lambda: _keys(context, "add"),
        revert=lambda: _remove_new_key(context),
        check=lambda: _keys(context, "check"),
        verify=lambda: _keys(context, "verify"),
    )
