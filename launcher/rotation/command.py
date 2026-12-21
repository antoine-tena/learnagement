"""Le déroulé de `rotate-secrets` : annoncer, demander, changer, ou revenir en arrière."""

import os
import secrets
from pathlib import Path

import click

from launcher import db_client
from launcher.config import CONTAINERS
from launcher.docker import docker_command
from launcher.env import ENV_FILE, load_env_file
from launcher.rotation.administrator import administrator_step
from launcher.rotation.catalog import JWT_KEY, JWT_KEY_ALIAS, rotated_names
from launcher.rotation.context import RotationContext
from launcher.rotation.databases import database_query, database_steps
from launcher.rotation.errors import IncompleteRevertError, RotationError
from launcher.rotation.files import (
    BACKUP_NOTE,
    backup_env,
    files_step,
    read_pending,
    write_pending,
)
from launcher.rotation.keycloak import keycloak_step
from launcher.rotation.plan import done_text, plan_text
from launcher.rotation.restic import restic_step
from launcher.rotation.services import require_stopped, services_up
from launcher.rotation.steps import Step, apply_steps, revert_steps
from launcher.secrets_state import PENDING_FILE_NAME
from launcher.tools import ask

ROOT = Path(".")
SECRET_BYTES = 32
CONFIRM_ANSWER = "oui"


def new_values(old: dict[str, str]) -> dict[str, str]:
    """Une valeur neuve par secret à changer ; l'ancien nom de la clé des jetons la suit."""
    names = rotated_names(old, db_client.db_engine())
    values = {name: secrets.token_hex(SECRET_BYTES) for name in names}
    if JWT_KEY in values and old.get(JWT_KEY_ALIAS):
        values[JWT_KEY_ALIAS] = values[JWT_KEY]
    return values


def _context(old: dict[str, str], new: dict[str, str]) -> RotationContext:
    env_name = old.get("ENV") or "dev"
    return RotationContext(docker_command(), env_name, CONTAINERS[env_name], old, new)


def build_steps(context: RotationContext) -> list[Step]:
    """La base change avant `.env`, qui vient en dernier."""
    steps = []
    if "data_mysql_backup" in context.containers and not db_client.is_postgres():
        steps.append(restic_step(context))
    if "keycloak" in context.containers:
        steps.append(keycloak_step(context))
    steps.append(administrator_step(context, database_query(context)))
    steps += database_steps(context)
    return [*steps, files_step(context)]


def _change(context: RotationContext) -> str:
    """Vérifie l'ancien, note de quoi revenir, puis applique ; renvoie la sauvegarde du `.env`."""
    steps = build_steps(context)
    for step in steps:
        step.check()
    backup = backup_env(context.root)
    context.notes[BACKUP_NOTE] = backup.name
    write_pending(context)
    pending = context.root / PENDING_FILE_NAME
    try:
        apply_steps(steps)
    except IncompleteRevertError:
        raise
    except BaseException:
        pending.unlink()
        raise
    pending.unlink()
    return backup.name


def _recover() -> None:
    """Une rotation coupée net : on revient à l'état d'avant, d'après les fichiers gardés."""
    root = ROOT
    new, notes = read_pending(root)
    old = load_env_file(root / notes[BACKUP_NOTE])
    context = _context(old, new)
    context.notes.update(notes)
    require_stopped(context)
    click.echo("Un changement de secrets a été interrompu : retour à l'état d'avant.")
    with services_up(context):
        revert_steps(build_steps(context))
    (context.root / PENDING_FILE_NAME).unlink()
    click.echo("L'instance est revenue à l'état d'avant. Relancez rotate-secrets pour changer.")


def run_rotation() -> None:
    if not ENV_FILE.exists():
        raise RotationError("Pas de .env ici : il n'y a aucun secret à changer.")
    old = load_env_file(ENV_FILE)
    os.environ.update(old)
    if (ROOT / PENDING_FILE_NAME).exists():
        _recover()
        return
    context = _context(old, new_values(old))
    click.echo(plan_text(context))
    require_stopped(context)
    question = "Changer ces secrets ? (oui/NON) "
    if ask(question, env_key="ANSWER_ROTATE_SECRETS").strip().lower() != CONFIRM_ANSWER:
        click.echo("Rien n'a été changé.")
        return
    with services_up(context):
        backup_name = _change(context)
    click.echo(done_text(context, backup_name))
