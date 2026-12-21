from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent.parent
SQL_DIR = ROOT / "database" / "migrations"
DATA_DIR = ROOT / "database" / "data"
INIT_DIR = ROOT / "database" / "docker-entrypoint-initdb.d"
DEFAULT_BACKUP_DIRECTORY = ROOT / "database" / "backup"

BACKUP_FORMAT = 1
HEADER_PREFIX = "-- learnagement-backup: "
BACKUP_MARKER = "__backup_"

# Tables d'historique des outils de migration : jamais sauvegardées, la restauration
# les recrée en rejouant les migrations.
MIGRATION_HISTORY_TABLES = ("flyway_schema_history", "alembic_version")

# Scripts à rejouer APRÈS le chargement des données (triggers). Aujourd'hui
# V0.99.0__trigger_init.sql : sa « version » 0.99 est un artifice d'ordre, pas une
# version de schéma. Avec Flyway il deviendrait un script répétable R__trigger_init.sql.
POST_LOAD_PATTERN = re.compile(r"trigger", re.IGNORECASE)

_VERSION_RE = re.compile(r"^(?:\d+_)?V(\d+(?:\.\d+)*)_")
