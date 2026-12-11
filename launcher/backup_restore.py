"""Restauration d'un instantané restic avec migration Flyway par étapes."""

from __future__ import annotations

import json
import logging
import os
import subprocess
from collections.abc import Callable, Sequence

from launcher import flyway
from launcher.db_client import ROOT_LOGIN, client_env, exec_in_mysql, run_mysql
from launcher.docker import docker_command

logger = logging.getLogger(__name__)

SCHEMA_TAG_PREFIX = "schema:"
UNKNOWN_SCHEMA_VERSION = "unknown"
DEFAULT_SNAPSHOT = "latest"
BACKUP_SCRIPT_IN_CONTAINER = "/opt/backup.sh"
FORBIDDEN_FTP_PREFIXES = ("ftp:", "rclone::ftp", "rclone:ftp:")
UNSUPPORTED_SCP_PREFIX = "scp:"


def _sql_ident(name: str) -> str:
    return "`" + name.replace("`", "``") + "`"


def validate_repository_url(repository: str) -> None:
    """Valide BACKUP_REPOSITORY sans jamais exposer l'URL ou ses identifiants dans l'erreur."""
    lowered = repository.strip().lower()
    if not lowered:
        return
    if lowered.startswith(FORBIDDEN_FTP_PREFIXES):
        raise ValueError(
            "Protocole FTP en clair interdit pour BACKUP_REPOSITORY "
            "(utilisez sftp: ou un montage sécurisé)."
        )
    if lowered.startswith(UNSUPPORTED_SCP_PREFIX):
        raise ValueError(
            "Protocole scp non géré directement par restic : utilisez sftp: (même canal SSH)."
        )


def extract_schema_version(tags: Sequence[str] | None) -> str | None:
    """Extrait la version Flyway depuis les étiquettes d'un instantané restic."""
    if not tags:
        return None
    for tag in tags:
        if tag.startswith(SCHEMA_TAG_PREFIX):
            version = tag.removeprefix(SCHEMA_TAG_PREFIX).strip()
            if version and version.lower() != UNKNOWN_SCHEMA_VERSION:
                return version
    return None


def parse_snapshot_schema_version(snapshots_json: str) -> str | None:
    """Lit la version Flyway depuis la sortie JSON de `restic snapshots <id> --json`."""
    payload = json.loads(snapshots_json)
    if not isinstance(payload, list) or not payload:
        return None
    snapshot = payload[-1]
    if not isinstance(snapshot, dict):
        return None
    tags = snapshot.get("tags")
    return extract_schema_version(tags if isinstance(tags, list) else None)


def backup_container() -> str:
    """Retourne le nom du conteneur sidecar de sauvegarde de l'instance."""
    return f"learnagement_data_mysql_backup_{os.environ['INSTANCE_NAME']}"


def read_sidecar_schema_version(snapshot: str = DEFAULT_SNAPSHOT) -> str | None:
    """Lit l'étiquette `schema:<version>` d'un snapshot via le conteneur sidecar."""
    command = [
        *docker_command(),
        "exec",
        backup_container(),
        "/bin/bash",
        BACKUP_SCRIPT_IN_CONTAINER,
        "schema-version",
        snapshot,
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    version = result.stdout.strip()
    if not version or version.lower() == UNKNOWN_SCHEMA_VERSION:
        return None
    return version


def stream_sidecar_dump_to_mysql(snapshot: str = DEFAULT_SNAPSHOT) -> None:
    """Transfère le dump SQL du snapshot restic vers MySQL en root (triggers inclus)."""
    dump_cmd = [
        *docker_command(),
        "exec",
        backup_container(),
        "/bin/bash",
        BACKUP_SCRIPT_IN_CONTAINER,
        "dump",
        snapshot,
    ]
    mysql_cmd = [*exec_in_mysql(), "mysql", "-u", ROOT_LOGIN, os.environ["MYSQL_DB"]]
    with subprocess.Popen(dump_cmd, stdout=subprocess.PIPE) as dump_proc:
        assert dump_proc.stdout is not None
        mysql_proc = subprocess.run(
            mysql_cmd,
            stdin=dump_proc.stdout,
            env=client_env("MYSQL_ROOT_PASSWORD"),
            check=False,
        )
        dump_proc.stdout.close()
        dump_rc = dump_proc.wait()
    if dump_rc != 0:
        raise RuntimeError(
            f"Extraction du snapshot restic '{snapshot}' impossible (code {dump_rc})"
        )
    if mysql_proc.returncode != 0:
        raise RuntimeError(f"Chargement SQL dans MySQL échoué (code {mysql_proc.returncode})")


def restore_snapshot_with_flyway(
    snapshot: str,
    *,
    database: str,
    read_schema_version: Callable[[str], str | None],
    execute_sql: Callable[[str], None],
    load_dump: Callable[[str], None],
    run_flyway: Callable[..., None],
) -> str | None:
    """Restaure un snapshot : base vide -> Flyway cible -> dump -> Flyway dernière version."""
    version = read_schema_version(snapshot)
    quoted_db = _sql_ident(database)
    logger.info("Réinitialisation de la base %s avant restauration de '%s'", database, snapshot)
    execute_sql(f"DROP DATABASE IF EXISTS {quoted_db}; CREATE DATABASE {quoted_db};")
    if version is not None:
        logger.info("Migration Flyway jusqu'à la version du snapshot (%s)", version)
        run_flyway("migrate", f"-target={version}")
    logger.info("Chargement du dump du snapshot '%s'", snapshot)
    load_dump(snapshot)
    logger.info("Migration Flyway jusqu'à la dernière version")
    run_flyway("migrate")
    return version


def restore_sidecar_snapshot(snapshot: str = DEFAULT_SNAPSHOT) -> str | None:
    """Restaure un snapshot du sidecar sur l'instance courante avec Flyway."""
    return restore_snapshot_with_flyway(
        snapshot,
        database=os.environ["MYSQL_DB"],
        read_schema_version=read_sidecar_schema_version,
        execute_sql=lambda sql: run_mysql(sql, is_root=True, with_db=False),
        load_dump=stream_sidecar_dump_to_mysql,
        run_flyway=flyway.run_flyway,
    )
