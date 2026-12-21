# coding=utf-8
"""
db_backup.py — Sauvegarde des DONNÉES de Learnagement, étiquetée par la version du schéma.

Principe
--------
Une sauvegarde ne contient que les données (pas de CREATE TABLE, pas de vue, pas de
trigger). Elle porte la version S du schéma sur lequel elle a été prise. Pour la
recharger sur un code plus récent (schéma C >= S) :

    1. base vide ;
    2. scripts de schéma de version <= S ;
    3. chargement de la sauvegarde ;
    4. scripts de schéma de version > S (ils transforment aussi les données) ;
    5. scripts « post-chargement » (triggers), qui ne doivent pas se déclencher
       pendant le chargement.

C'est exactement ce que fait déjà database/data avec les jeux V0.3.8__data_… ; la
sauvegarde est un « jeu de données » comme les autres, mais daté et versionné.

Aujourd'hui les étapes 2 à 5 sont matérialisées dans database/docker-entrypoint-initdb.d
(exécuté par l'image MySQL / PostgreSQL au premier démarrage du volume). Avec un
outil de migration, la même séquence devient :
    Flyway  : flyway migrate -target=S ; chargement ; flyway migrate
    Alembic : alembic upgrade <rev S> ; chargement ; alembic upgrade head

Format du fichier
-----------------
    V<S>__backup_<instance>_<horodatage>.sql
La première ligne est un en-tête lisible par machine :
    -- learnagement-backup: {"format": 1, "schema_version": "0.4.0", "engine": "mysql", ...}
Le reste est un dump natif du SGBD (mysqldump / pg_dump), données seules,
INSERT avec noms de colonnes.
"""
from launcher.db_backup.backup import backup_filename, perform_backup
from launcher.db_backup.current_version import current_schema_version
from launcher.db_backup.engine import db_engine
from launcher.db_backup.restore import read_backup_header, restore_plan, prepare_restore
from launcher.db_backup.settings import (
    ROOT,
    SQL_DIR,
    DATA_DIR,
    INIT_DIR,
    DEFAULT_BACKUP_DIRECTORY,
    BACKUP_FORMAT,
    HEADER_PREFIX,
    BACKUP_MARKER,
    MIGRATION_HISTORY_TABLES,
    POST_LOAD_PATTERN,
)
from launcher.db_backup.versions import (
    parse_version,
    version_str,
    is_post_load,
    schema_scripts,
    post_load_scripts,
    code_schema_version,
)
