from __future__ import annotations

import json
import logging
import os
import re
import shutil
from pathlib import Path

from launcher.config import GREEN, YELLOW, NC
from launcher.db_backup.engine import db_engine
from launcher.db_backup.settings import SQL_DIR, INIT_DIR, BACKUP_FORMAT, HEADER_PREFIX
from launcher.db_backup.versions import (
    parse_version,
    version_str,
    schema_scripts,
    post_load_scripts,
    code_schema_version,
)


#############################################################
# Restauration (au lancement, sur un volume BD vide)

def read_backup_header(path: str | os.PathLike) -> dict:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        first = f.readline()
    if not first.startswith(HEADER_PREFIX):
        raise ValueError(f"{path} n'est pas une sauvegarde Learnagement (en-tête absent). "
                         "Les anciennes sauvegardes 0_struct/5_data/99_trigger ne sont pas versionnées.")
    header = json.loads(first[len(HEADER_PREFIX):])
    if header.get("format") != BACKUP_FORMAT:
        raise ValueError(f"Format de sauvegarde {header.get('format')} non supporté (attendu {BACKUP_FORMAT})")
    return header


def restore_plan(backup: Path, sql_dir: Path = SQL_DIR) -> list[Path]:
    """
    Ordre d'exécution : schéma <= S, sauvegarde, schéma > S, post-chargement.
    Indépendant de docker : c'est cette séquence qu'un outil de migration rejouera.
    """
    header = read_backup_header(backup)
    if header["engine"] != db_engine():
        raise ValueError(f"Sauvegarde {header['engine']}, base actuelle {db_engine()} : "
                         "un dump natif ne passe pas d'un SGBD à l'autre (conversion ponctuelle à faire, "
                         "par ex. avec pgloader, lors de la migration vers PostgreSQL).")
    if not re.fullmatch(r"\d+(\.\d+)*", header["schema_version"]):
        raise ValueError(f"Version '{header['schema_version']}' non ordonnable (révision Alembic ?) : "
                         "restaurer avec `alembic upgrade <rev>`, chargement, `alembic upgrade head`.")
    saved = tuple(int(x) for x in header["schema_version"].split("."))
    code = code_schema_version(sql_dir)
    if code is None:
        raise ValueError(f"Aucun script de schéma dans {sql_dir}")
    if saved > code:
        raise ValueError(f"Sauvegarde en {version_str(saved)}, plus récente que le code ({version_str(code)}) : "
                         "mettre le code à jour avant de restaurer.")

    scripts = schema_scripts(sql_dir)
    if saved not in {parse_version(f.name) for f in scripts}:
        logging.warning(f"{YELLOW}Aucun script de schéma en version {version_str(saved)} : "
                        f"la sauvegarde est chargée après le dernier script antérieur.{NC}")
    before = [f for f in scripts if parse_version(f.name) <= saved]
    after = [f for f in scripts if parse_version(f.name) > saved]
    return before + [backup] + after + post_load_scripts(sql_dir)


def prepare_restore(backup: str | os.PathLike, init_dir: Path = INIT_DIR, sql_dir: Path = SQL_DIR) -> None:
    """
    Reconstruit database/docker-entrypoint-initdb.d pour qu'au premier démarrage du volume la base
    soit construite selon restore_plan(). Les fichiers sont préfixés par leur rang (0001_, 0002_…)
    car l'image MySQL les exécute dans l'ordre alphabétique, qui ne respecte ni V0.10 > V0.9
    ni les noms en '_' simple / '__' double (V0.4.0__backup < V0.4.0_update…).
    database/data est volontairement ignoré : la sauvegarde contient déjà toutes les données.
    """
    backup = Path(backup).resolve()
    plan = restore_plan(backup, sql_dir)
    header = read_backup_header(backup)

    if init_dir.exists():
        shutil.rmtree(init_dir)
    init_dir.mkdir(parents=True)
    for rank, src in enumerate(plan, start=1):
        shutil.copy(src, init_dir / f"{rank:04d}_{src.name}")

    logging.info(f"{GREEN}Restore prepared: backup schema {header['schema_version']} "
                 f"-> code schema {version_str(code_schema_version(sql_dir))} "
                 f"({len(plan)} scripts in {init_dir}){NC}")
