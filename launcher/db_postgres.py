"""Opérations PostgreSQL 17 du lanceur : compte API, administrateur, sauvegardes."""

import logging
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from launcher.config import GREEN, NC
from launcher.db_client import (
    exec_in_postgres,
    postgres_container,
    postgres_env,
    run_postgres,
)
from launcher.docker import docker_command

logger = logging.getLogger(__name__)

PG_DUMP_BASE_OPTIONS = ("--no-owner", "--no-acl")


def _pg_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _pg_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def ensure_postgres_api_user() -> None:
    """Crée ou met à jour le rôle PostgreSQL restreint de l'API (DML + EXECUTE uniquement)."""
    api_user_raw = os.environ["POSTGRES_API_USER"]
    api_user = _pg_ident(api_user_raw)
    api_user_lit = _pg_quote(api_user_raw)
    api_password = _pg_quote(os.environ["POSTGRES_API_PASSWORD"])
    database = _pg_ident(os.environ["POSTGRES_DB"])
    sql = "\n".join(
        [
            "DO $$",
            "BEGIN",
            f"  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = {api_user_lit}) THEN",
            f"    CREATE ROLE {api_user} LOGIN PASSWORD {api_password};",
            "  ELSE",
            f"    ALTER ROLE {api_user} WITH LOGIN PASSWORD {api_password};",
            "  END IF;",
            "END $$;",
            f"REVOKE ALL ON DATABASE {database} FROM {api_user};",
            f"GRANT CONNECT ON DATABASE {database} TO {api_user};",
            f"GRANT USAGE ON SCHEMA public TO {api_user};",
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {api_user};",
            f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {api_user};",
            f"GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO {api_user};",
            # Les vues et les tables créées ensuite : au premier démarrage, ExplicitSecondaryKs_*.
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {api_user};",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
            f"GRANT USAGE, SELECT ON SEQUENCES TO {api_user};",
        ]
    )
    run_postgres(sql, with_db=True)
    logger.info("%sAPI PostgreSQL role ready%s", GREEN, NC)


def create_postgres_administrator(hashed_password: str) -> None:
    """Crée le compte administrateur ; un compte déjà présent n'est pas une erreur."""
    sql = (
        "INSERT INTO LNM_administratif "
        "(id_administratif, nom, prenom, mail, login, password, password_updated) "
        "SELECT COALESCE(MAX(id), 0) + 1, 'Administrator', 'Administrator', "
        f"'administrator@lnm.fr', NULL, {_pg_quote(hashed_password)}, 0 "
        "FROM account_id WHERE TRUE ON CONFLICT DO NOTHING;"
    )
    run_postgres(sql, with_db=True)
    logger.info("%sAdministrator ready (PostgreSQL)%s", GREEN, NC)


def _pg_dump(target: Path, *options: str) -> None:
    """pg_dump atomique dans `target` via un fichier temporaire `.part`."""
    part = target.with_name(target.name + ".part")
    try:
        with part.open("wb") as file:
            subprocess.run(
                [
                    *exec_in_postgres(),
                    "pg_dump",
                    "-h",
                    "127.0.0.1",
                    "-U",
                    os.environ["POSTGRES_USER"],
                    *PG_DUMP_BASE_OPTIONS,
                    *options,
                    os.environ["POSTGRES_DB"],
                ],
                stdout=file,
                env=postgres_env(),
                check=True,
            )
        part.replace(target)
    finally:
        part.unlink(missing_ok=True)


def backup_postgres(folder: Path) -> None:
    """Sauvegarde séparément structure, données et triggers/contraintes post-data."""
    logger.info("%sBackUp PostgreSQL DB%s", GREEN, NC)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f")
    subprocess.run(
        [*docker_command(), "exec", "-i", postgres_container(), "postgres", "--version"],
        check=True,
    )
    _pg_dump(folder / f"0_struct_{stamp}.sql", "--section=pre-data")
    _pg_dump(folder / f"5_data_{stamp}.sql", "--section=data")
    _pg_dump(folder / f"99_trigger_{stamp}.sql", "--section=post-data")


def extract_postgres_structure(target: Path) -> None:
    """Extrait la structure seule (tables, commentaires, vues, fonctions, triggers)."""
    logger.info("%sStructure PostgreSQL DB%s -> %s", GREEN, NC, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    _pg_dump(target, "--schema-only")
