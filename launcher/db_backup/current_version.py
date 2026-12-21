from __future__ import annotations

import re
from pathlib import Path

from launcher.db_backup.engine import _query
from launcher.db_backup.settings import DATA_DIR, INIT_DIR, BACKUP_MARKER
from launcher.db_backup.versions import parse_version, version_str, is_post_load


#############################################################
# Version du schéma de la base en cours

def _version_from_init_dir(init_dir: Path = INIT_DIR, data_dir: Path = DATA_DIR) -> tuple[int, ...] | None:
    """
    Sans outil de migration, la base n'a été construite qu'une fois, par les scripts copiés
    dans database/docker-entrypoint-initdb.d au premier lancement. Ce dossier (conservé jusqu'au
    --from-scratch) est donc la trace de la version du schéma réellement appliquée.
    On en exclut les jeux de données (présents dans database/data), les sauvegardes et les triggers.
    """
    if not init_dir.is_dir():
        return None
    data_names = {f.name for f in data_dir.glob("*")} if data_dir.is_dir() else set()
    versions = []
    for f in init_dir.iterdir():
        name = re.sub(r"^\d+_(?=V)", "", f.name)       # retire le préfixe d'ordre éventuel
        if (f.suffix == ".sql" and name not in data_names and BACKUP_MARKER not in name
                and not is_post_load(name) and parse_version(name)):
            versions.append(parse_version(name))
    return max(versions) if versions else None


def current_schema_version() -> tuple[str, str]:
    """
    Renvoie (version, source). Ordre de recherche :
      1. flyway_schema_history (si Flyway est adopté) ;
      2. alembic_version       (si Alembic est adopté : la version est alors un hash) ;
      3. database/docker-entrypoint-initdb.d (situation actuelle, sans outil de migration).
    """
    try:
        rows = _query("SELECT version FROM flyway_schema_history WHERE success AND version IS NOT NULL")
        versions = [tuple(int(x) for x in r.split(".")) for r in rows if re.fullmatch(r"\d+(\.\d+)*", r)]
        if versions:
            return version_str(max(versions)), "flyway_schema_history"
    except RuntimeError:
        pass  # table absente
    try:
        rows = _query("SELECT version_num FROM alembic_version")
        if rows:
            return rows[0], "alembic_version"
    except RuntimeError:
        pass
    version = _version_from_init_dir()
    if version:
        return version_str(version), "database/docker-entrypoint-initdb.d"
    raise RuntimeError("Version du schéma introuvable : ni table d'historique de migration, ni "
                       "database/docker-entrypoint-initdb.d. Préciser --schema-version.")
