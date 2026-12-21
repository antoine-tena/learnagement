from __future__ import annotations

import datetime
import json
import logging
import os
import re
import subprocess
from pathlib import Path

import dotenv

from launcher.config import GREEN, NC
from launcher.db_backup.current_version import current_schema_version
from launcher.db_backup.engine import db_engine, _user, _database, _exec_cmd, _query, _base_tables
from launcher.db_backup.settings import (
    ROOT,
    DEFAULT_BACKUP_DIRECTORY,
    BACKUP_FORMAT,
    HEADER_PREFIX,
    BACKUP_MARKER,
    MIGRATION_HISTORY_TABLES,
)


#############################################################
# Sauvegarde

def _dump_command(tables: list[str]) -> tuple[list[str], dict]:
    if db_engine() == "postgresql":
        args = ["pg_dump", "-U", _user(), "-d", _database(),
                "--data-only", "--column-inserts", "--disable-triggers",
                "--no-owner", "--no-privileges"]
        args += [f"--exclude-table={t}" for t in MIGRATION_HISTORY_TABLES]
        return _exec_cmd(*args)
    args = ["mysqldump", "-u", _user(),
            "--no-create-info",          # données seules
            "--skip-triggers",           # les triggers sont recréés après chargement
            "--complete-insert",         # INSERT (col1, col2…) : survit aux ajouts de colonnes
            "--skip-extended-insert",    # une ligne par INSERT, comme avant (diff lisible)
            "--single-transaction",      # instantané cohérent sans verrouiller la base
            "--hex-blob",
            "--skip-comments", "--no-tablespaces",
            "--default-character-set=utf8mb4",
            _database(), *tables]        # liste explicite des tables : ni vues ni historique
    return _exec_cmd(*args)


def _server_version() -> str:
    try:
        return _query("SELECT version()")[0]
    except (RuntimeError, IndexError):
        return "unknown"


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True)
        return out.stdout.strip() or None
    except OSError:
        return None


def backup_filename(schema_version: str, instance: str, now: str) -> str:
    if re.fullmatch(r"\d+(\.\d+)*", schema_version):
        return f"V{schema_version}{BACKUP_MARKER}{instance}_{now}.sql"
    # révision Alembic (hash) : pas de préfixe V, la version reste dans l'en-tête
    return f"backup_{instance}_{now}__rev_{schema_version}.sql"


def perform_backup(backup_folder: str | os.PathLike = DEFAULT_BACKUP_DIRECTORY,
                   schema_version: str | None = None) -> Path:
    """
    Sauvegarde les données de la base dans un fichier unique et le renvoie.
    Utilisable par la commande `backupDB` et par une sauvegarde planifiée.
    """
    dotenv.load_dotenv()
    folder = Path(backup_folder)
    if not folder.is_absolute():
        folder = ROOT / folder
    folder.mkdir(parents=True, exist_ok=True)

    if schema_version:
        source = "option --schema-version"
    else:
        schema_version, source = current_schema_version()

    tables = _base_tables()
    now = datetime.datetime.now()
    instance = os.environ.get("INSTANCE_NAME", "learnagement")
    header = {
        "format": BACKUP_FORMAT,
        "schema_version": schema_version,
        "schema_version_source": source,
        "engine": db_engine(),
        "server_version": _server_version(),
        "database": _database(),
        "instance": instance,
        "created_at": now.isoformat(timespec="seconds"),
        "git_commit": _git_commit(),
        "tables": len(tables),
    }
    target = folder / backup_filename(schema_version, instance, now.strftime("%Y%m%d%H%M%S"))
    part = target.with_name(target.name + ".part")

    cmd, env = _dump_command(tables)
    try:
        with open(part, "wb") as out:
            out.write((HEADER_PREFIX + json.dumps(header, ensure_ascii=False) + "\n").encode("utf-8"))
            out.flush()
            result = subprocess.run(cmd, stdout=out, stderr=subprocess.PIPE, env=env)
        if result.returncode != 0:
            raise RuntimeError(f"Dump échoué ({result.returncode}) : "
                               f"{result.stderr.decode(errors='replace').strip()}")
        os.replace(part, target)        # écriture atomique : jamais de sauvegarde à moitié écrite
    finally:
        part.unlink(missing_ok=True)

    logging.info(f"{GREEN}Backup DB (schema {schema_version}, source: {source}) -> {target}{NC}")
    return target
