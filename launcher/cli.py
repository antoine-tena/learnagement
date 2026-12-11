"""Les commandes du lanceur : `python Learnagement.py <commande>`."""

import asyncio
import json
import logging
import os
import signal
import sys
from pathlib import Path
from types import FrameType

import click
import dotenv
from click_default_group import DefaultGroup

from launcher import compose, db, docker, e2e, instance, lab, personal_data, traefik
from launcher.access_urls import log_access_urls
from launcher.config import CONTAINERS, GREEN, NC, PROD_ENV, RED, YELLOW, envs
from launcher.env import load_env
from launcher.fake_data import DEFAULT_SEED, FakeDataSize
from launcher.fake_data.install import write_fake_data
from launcher.git import get_branch
from launcher.local_cert import generate_traefik_local_cert
from launcher.projects import find_project
from launcher.tools import protect_tty

logging.basicConfig(
    format=f"{RED}Learnagement [%(filename)s:%(lineno)d] |{NC}  "
    "%(asctime)s,%(msecs)03d - %(levelname)s - %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

ENV_CHOICES = click.Choice(sorted(envs))
ENV_HELP = "Environment to use: " + ", ".join(sorted(envs))


def _security_check() -> None:
    branch = get_branch()
    env = os.environ["ENV"]
    if branch == "main" and env != "prod":
        logger.error(
            "%sSECURITY ALERT: App run from main branch without 'ENV' "
            "environment variable set as 'prod'%s",
            RED,
            NC,
        )
        sys.exit(1)
    if branch == "prerelease" and env != "prod":
        logger.warning(
            "%sSECURITY WARNING: App run from prerelease branch without 'ENV' "
            "environment variable set as 'prod'%s",
            YELLOW,
            NC,
        )
    else:
        logger.info("%sApp run from '%s' branch with '%s' environment%s", GREEN, branch, env, NC)


async def _setup_administrator() -> None:
    """Migre la base, prépare le compte API, les vues et l'administrateur, puis attend."""
    await db.wait_for_mysql_healthy()
    await asyncio.to_thread(db.migrate_database)
    await db.ensure_api_user_with_retry()
    await db.sync_secondary_key_views_with_retry()
    await db.create_administrator_with_retry()
    await compose.wait_for_all_ready()
    await asyncio.to_thread(log_access_urls)
    logger.info("%sAdmin is deactivated by default%s", GREEN, NC)


async def _run_instance(options: list[str]) -> None:
    """Lance compose et prépare l'administrateur en parallèle : `up` peut rester au premier plan."""
    up = asyncio.create_task(asyncio.to_thread(docker.compose_up, options))
    setup = asyncio.create_task(_setup_administrator())
    await asyncio.wait({up, setup}, return_when=asyncio.FIRST_EXCEPTION)
    for task in (up, setup):
        if task.done() and task.exception() is not None:
            setup.cancel()
            raise task.exception()
    await asyncio.gather(up, setup)


def _production_options(options: list[str]) -> list[str]:
    """En production le code est dans l'image : sans reconstruction, le démarrage garde l'ancien."""
    if os.environ["ENV"] != PROD_ENV or "--build" in options:
        return options
    return ["--build", *options]


def _prepare_traefik_certificate() -> None:
    """Le certificat de Traefik en mode local, signé par l'autorité locale de l'instance."""
    containers = CONTAINERS[os.environ["ENV"]]
    if traefik.uses_local_tls(dict(os.environ), containers):
        generate_traefik_local_cert()


def _start(options: list[str]) -> None:
    dotenv.load_dotenv()
    if instance.is_running():
        logger.warning("%sInstance already running%s", YELLOW, NC)
        return

    load_env()
    db.prepare_init_files()
    db.prepare_initial_data()
    _prepare_traefik_certificate()
    compose.write_compose_file(CONTAINERS[os.environ["ENV"]])
    _security_check()
    try:
        asyncio.run(_run_instance(_production_options(options)))
    finally:
        docker.compose_down()


@click.group(cls=DefaultGroup, default="start", default_if_no_args=True)
def cli() -> None:
    pass


@cli.command(help="Generate environment without starting the application")
@click.option("--env", type=ENV_CHOICES, default="dev", help=ENV_HELP)
def generate_env(env: str) -> None:
    load_env(env)


@cli.command(help="Start the application")
@click.option(
    "--docker-options",
    "--docker_options",
    "--docker_option",
    "docker_option",
    default=None,
    help="See podman compose options",
)
@click.option("--restart", is_flag=True, help="Restart the application")
@click.option("--rebuild", is_flag=True, help="Rebuild Docker images")
@click.option("--test", is_flag=True, help="Test options without starting the application")
@click.option(
    "--from-scratch",
    "--from_scratch",
    "from_scratch",
    is_flag=True,
    help="Reset the application to its initial state (IRREVERSIBLE)",
)
@click.option(
    "--env",
    type=ENV_CHOICES,
    default=None,
    help="Environment to use, (use previously used if not set)",
)
def start(
    docker_option: str | None,
    restart: bool,
    rebuild: bool,
    test: bool,
    from_scratch: bool,
    env: str | None,
) -> None:
    options = docker.parse_docker_options(docker_option)
    if restart:
        if test:
            logger.warning("%sYou cannot test restart.%s", YELLOW, NC)
            return
        logger.warning("%sRestart sometimes unstable.%s", YELLOW, NC)
        dotenv.load_dotenv()
        docker.compose_down()

    if from_scratch:
        instance.reset()

    if env:
        instance.switch_env(env)
        rebuild = True

    if test:
        return
    _start(["--build", *options] if rebuild else options)


@cli.command(name="backupdb", help="Backup the database (structure, data and triggers)")
@click.option("--backup_folder", default="database/backup", type=click.Path(path_type=Path))
def backup_db(backup_folder: Path) -> None:
    dotenv.load_dotenv()
    db.backup(backup_folder)


@cli.command(name="structuredb", help="Extract the database structure with its comments")
@click.option("--output", default="database/backup/structure.sql", type=click.Path(path_type=Path))
def structure_db(output: Path) -> None:
    dotenv.load_dotenv()
    db.extract_structure(output)


@cli.command(name="exportinstance", help="Export the current instance as a zip archive")
def export_instance() -> None:
    dotenv.load_dotenv()
    instance.export()


@cli.command(help="Import an instance from a zip archive")
@click.option("--file", "archive", required=True, type=click.Path(exists=True, path_type=Path))
def import_instance(archive: Path) -> None:
    dotenv.load_dotenv()
    instance.import_archive(archive)


@cli.command(
    name="fake-data",
    help=(
        "Write fictitious data on the public curricula into database/data "
        "(read at first start only)"
    ),
)
@click.option(
    "--size",
    type=click.Choice([size.value for size in FakeDataSize]),
    default=FakeDataSize.SMALL.value,
)
@click.option("--seed", type=int, default=DEFAULT_SEED, help="Same seed, same file")
@click.option("--output", default=db.DATA_DIR, type=click.Path(path_type=Path))
def fake_data(size: str, seed: int, output: Path) -> None:
    fake_file = write_fake_data(output, FakeDataSize(size), seed)
    click.echo(f"Fictitious data written to '{fake_file}'; test accounts: see README.")


@cli.command(name="e2e", help="Run Playwright E2E walkthrough on a disposable fake-data instance")
@click.option(
    "--mode",
    type=click.Choice([traefik.MODE_LOCAL, traefik.MODE_DOMAIN]),
    default=traefik.MODE_LOCAL,
    help="Traefik mode for the disposable instance",
)
@click.option(
    "--size",
    type=click.Choice([size.value for size in FakeDataSize]),
    default=FakeDataSize.SMALL.value,
)
@click.option("--domain", default=e2e.DEFAULT_E2E_DOMAIN, help="Domain name used in domain mode")
@click.option("--keep", is_flag=True, help="Keep the disposable instance running after tests")
def e2e_command(mode: str, size: str, domain: str, keep: bool) -> None:
    e2e.run_e2e(mode=mode, size=FakeDataSize(size), domain=domain, keep=keep)


@cli.command(
    name="purge-personal-data",
    help="Anonymise les étudiants sortis depuis plus de DATA_RETENTION_DAYS jours",
)
@click.option("--dry-run", is_flag=True, help="Compte les étudiants sans modifier la base")
@click.option(
    "--student-id",
    type=int,
    default=None,
    help="Anonymise immédiatement cet étudiant (droit à l'effacement RGPD)",
)
def purge_personal_data_cmd(dry_run: bool, student_id: int | None) -> None:
    dotenv.load_dotenv()
    try:
        count = personal_data.purge_personal_data(dry_run=dry_run, student_id=student_id)
    except (ValueError, RuntimeError) as error:
        raise click.ClickException(str(error)) from error
    if dry_run:
        click.echo(f"{count} étudiant(s) éligible(s) à l'anonymisation (dry-run).")
    else:
        click.echo(f"{count} étudiant(s) anonymisé(s).")


@cli.command(
    name="export-personal-data",
    help="Exporte en JSON toutes les données d'un étudiant (droit d'accès RGPD)",
)
@click.argument("student_id", type=int)
@click.option("--output", type=click.Path(path_type=Path), default=None)
def export_personal_data_cmd(student_id: int, output: Path | None) -> None:
    dotenv.load_dotenv()
    try:
        payload = personal_data.export_personal_data(student_id)
    except (LookupError, RuntimeError) as error:
        raise click.ClickException(str(error)) from error
    rendered = json.dumps(payload, ensure_ascii=False, indent=2)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
        click.echo(f"Export écrit dans '{output}'.")
    else:
        click.echo(rendered)


@cli.command(help="Stop application")
def stop() -> None:
    dotenv.load_dotenv()
    docker.compose_down()


@cli.group(help="Créer, lancer, vérifier et promouvoir un projet du lab")
def lab_group() -> None:
    pass


cli.add_command(lab_group, name="lab")


@lab_group.command(name="new", help="Crée un projet dans lab/ depuis un modèle")
@click.argument("model")
@click.argument("name")
def lab_new_cmd(model: str, name: str) -> None:
    target = lab.lab_new(model, name)
    click.echo(f"Projet créé dans `{target}`.")


@lab_group.command(name="run", help="Lance le projet avec l'API et les données fictives")
@click.argument("name")
def lab_run_cmd(name: str) -> None:
    if find_project(name) is None:
        raise click.ClickException(f"Projet `{name}` introuvable dans `lab/` ou `app/projects/`.")
    dotenv.load_dotenv()
    load_env("dev")
    os.environ.setdefault("TRAEFIK_MODE", traefik.MODE_LOCAL)
    if not any(db.DATA_DIR.glob("*.sql")):
        write_fake_data(db.DATA_DIR, FakeDataSize.SMALL, DEFAULT_SEED)
    db.prepare_init_files()
    db.prepare_initial_data()
    containers = ["socket_proxy", "traefik", "data_mysql", "backend", "web"]
    if traefik.resolve_mode(dict(os.environ), containers) == traefik.MODE_LOCAL:
        generate_traefik_local_cert()
    compose.write_compose_file(containers)
    try:
        asyncio.run(_run_instance([]))
    finally:
        docker.compose_down()


@lab_group.command(name="check", help="Vérifie fiche, routes, secrets, image, tests et accueil")
@click.argument("name")
def lab_check_cmd(name: str) -> None:
    errors = lab.lab_check(name)
    if errors:
        for line in errors:
            click.echo(line, err=True)
        sys.exit(1)
    click.echo(f"Projet `{name}` : tous les contrôles sont verts.")


@lab_group.command(name="promote", help="Déplace un projet validé vers app/projects/")
@click.argument("name")
def lab_promote_cmd(name: str) -> None:
    branch = lab.lab_promote(name)
    click.echo(f"Projet `{name}` promu dans `app/projects/{name}` sur la branche `{branch}`.")


@cli.command()
def gui() -> None:
    """Lance l'interface graphique click-gui-runner pour explorer cette application."""
    try:
        from click_gui_runner.__main__ import main as gui_main
    except ImportError as error:
        raise click.ClickException(
            "click-gui-runner n'est pas installé : il n'est pas publié sur PyPI."
        ) from error
    gui_main(caller=str(Path("Learnagement.py").resolve()))


def handle_signal(_signum: int, _frame: FrameType | None) -> None:
    """Interrompt le lancement : l'arrêt des conteneurs se fait dans `_start`."""
    raise KeyboardInterrupt


def main() -> None:
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)
    protect_tty()
    cli()
