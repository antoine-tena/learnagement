"""Sous-commandes `lab` et RGPD du lanceur."""

import asyncio
import json
import os
import subprocess
import sys
from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Any

import click
import dotenv

from launcher import backup_restore, compose, db, docker, doctor, lab, personal_data, traefik
from launcher.env import load_env
from launcher.fake_data import DEFAULT_SEED, FakeDataSize
from launcher.fake_data.install import write_fake_data
from launcher.local_cert import generate_traefik_local_cert
from launcher.projects import find_project
from launcher.rotation import run_rotation


def _register_restore_command(cli_group: click.Group) -> None:
    @cli_group.command(
        name="restore-backup",
        help="Restaure un instantané restic du sidecar avec migration Flyway par étapes",
    )
    @click.argument("snapshot", default=backup_restore.DEFAULT_SNAPSHOT)
    def restore_backup_cmd(snapshot: str) -> None:
        dotenv.load_dotenv()
        try:
            version = backup_restore.restore_sidecar_snapshot(snapshot)
        except (ValueError, RuntimeError) as error:
            raise click.ClickException(str(error)) from error
        suffix = f" (schéma {version} -> dernière version)" if version else " (schéma non étiqueté)"
        click.echo(f"Instantané '{snapshot}' restauré{suffix}.")


def _register_doctor_command(cli_group: click.Group) -> None:
    """Pour l'aide : `Learnagement.py` lance `doctor` avant d'arriver ici."""

    @cli_group.command(name="doctor", help="Dit pourquoi Learnagement ne démarre pas (lecture)")
    def doctor_cmd() -> None:
        sys.exit(doctor.main())


def _register_rotation_command(cli_group: click.Group) -> None:
    @cli_group.command(name="rotate-secrets", help="Change tous les secrets de l'instance arrêtée")
    def rotate_secrets_cmd() -> None:
        dotenv.load_dotenv()
        try:
            run_rotation()
        except (ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            raise click.ClickException(str(error)) from error


def register_extra_commands(
    cli_group: click.Group,
    run_instance: Callable[[list[str]], Coroutine[Any, Any, None]],
) -> None:
    """Enregistre `lab`, RGPD, restauration, diagnostic et secrets sur le groupe CLI."""
    _register_restore_command(cli_group)
    _register_doctor_command(cli_group)
    _register_rotation_command(cli_group)

    @cli_group.command(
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

    @cli_group.command(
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

    @cli_group.group(name="lab", help="Créer, lancer, vérifier et promouvoir un projet du lab")
    def lab_group() -> None:
        pass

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
            raise click.ClickException(
                f"Projet `{name}` introuvable dans `lab/` ou `app/projects/`."
            )
        dotenv.load_dotenv()
        load_env("dev")
        os.environ.setdefault("TRAEFIK_MODE", traefik.MODE_LOCAL)
        if not any(db.DATA_DIR.glob("*.sql")):
            write_fake_data(db.DATA_DIR, FakeDataSize.SMALL, DEFAULT_SEED)
        db.prepare_init_files()
        db.prepare_initial_data()
        containers = ["socket_proxy", "traefik", "data_mysql", "flyway", "backend", "web"]
        if traefik.resolve_mode(dict(os.environ), containers) == traefik.MODE_LOCAL:
            generate_traefik_local_cert()
        compose.write_compose_file(containers)
        try:
            asyncio.run(db.migrate_and_seed())
            asyncio.run(run_instance([]))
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
