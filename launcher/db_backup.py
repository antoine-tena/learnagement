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
from __future__ import annotations

import datetime
import json
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path

import dotenv

from launcher.config import RED, GREEN, YELLOW, NC

ROOT = Path(__file__).resolve().parent.parent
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


#############################################################
# Versions et scripts

def parse_version(filename: str) -> tuple[int, ...] | None:
    """'V0.3.8_clean_CAS_login.sql' -> (0, 3, 8). Ignore un éventuel préfixe d'ordre '0007_'."""
    match = _VERSION_RE.match(filename)
    return tuple(int(x) for x in match.group(1).split(".")) if match else None


def version_str(version: tuple[int, ...]) -> str:
    return ".".join(str(x) for x in version)


def is_post_load(filename: str) -> bool:
    return bool(POST_LOAD_PATTERN.search(filename))


def schema_scripts(sql_dir: Path = SQL_DIR) -> list[Path]:
    """Scripts de schéma versionnés (hors post-chargement), triés par version puis par nom."""
    files = [f for f in sql_dir.glob("V*.sql") if parse_version(f.name) and not is_post_load(f.name)]
    return sorted(files, key=lambda f: (parse_version(f.name), f.name))


def post_load_scripts(sql_dir: Path = SQL_DIR) -> list[Path]:
    files = [f for f in sql_dir.glob("V*.sql") if parse_version(f.name) and is_post_load(f.name)]
    return sorted(files, key=lambda f: (parse_version(f.name), f.name))


def code_schema_version(sql_dir: Path = SQL_DIR) -> tuple[int, ...] | None:
    """Version du schéma attendue par le code (dernier script de database/migrations)."""
    scripts = schema_scripts(sql_dir)
    return parse_version(scripts[-1].name) if scripts else None


#############################################################
# Accès au SGBD (via docker exec : le port de la BD n'est jamais publié)

def _env(*names: str, default: str | None = None) -> str | None:
    """Premier nom défini : DB_* (futur, neutre) puis MYSQL_* (actuel)."""
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return default


def db_engine() -> str:
    """'mysql' (défaut) ou 'postgresql', d'après DB_ENGINE ou DB_DRIVER (db/connection.py)."""
    explicit = (os.environ.get("DB_ENGINE") or "").strip().lower()
    if explicit:
        return "postgresql" if explicit.startswith("postgres") else explicit
    driver = (os.environ.get("DB_DRIVER") or "").lower()
    return "postgresql" if driver.startswith("postgres") else "mysql"


def _container() -> str:
    return _env("DB_SERVER", "MYSQL_SERVER") or "learnagement_data_mysql_" + os.environ["INSTANCE_NAME"]


def _user() -> str:
    return _env("DB_USER_LOGIN", "MYSQL_USER_LOGIN")


def _password() -> str:
    return _env("DB_USER_PASSWORD", "MYSQL_USER_PASSWORD") or ""


def _database() -> str:
    return _env("DB_NAME", "MYSQL_DB", default="learnagement")


def _exec_cmd(*args: str) -> tuple[list[str], dict]:
    """
    Commande `docker exec` dans le conteneur BD. Le mot de passe passe par l'environnement
    du processus (-e VAR sans valeur) : il n'apparaît ni dans la ligne de commande ni dans
    `ps`. Pas de -t : sinon stderr est mélangé à stdout (ancienne « bidouille »).
    """
    if db_engine() == "postgresql":
        pwd_var = "PGPASSWORD"
    else:
        pwd_var = "MYSQL_PWD"
    cmd = os.environ["DOCKER_COMMAND"].split(" ") + ["exec", "-i", "-e", pwd_var, _container(), *args]
    return cmd, {**os.environ, pwd_var: _password()}


def _query(sql: str) -> list[str]:
    """Exécute une requête, renvoie la première colonne de chaque ligne. Lève RuntimeError."""
    if db_engine() == "postgresql":
        cmd, env = _exec_cmd("psql", "-U", _user(), "-d", _database(), "-tA", "-v", "ON_ERROR_STOP=1", "-c", sql)
    else:
        cmd, env = _exec_cmd("mysql", "-u", _user(), "-N", "-B", "-e", sql, _database())
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return [line.split("\t")[0] for line in result.stdout.splitlines() if line.strip()]


def _base_tables() -> list[str]:
    if db_engine() == "postgresql":
        sql = ("SELECT table_name FROM information_schema.tables "
               "WHERE table_schema = current_schema() AND table_type = 'BASE TABLE' ORDER BY table_name")
    else:
        sql = ("SELECT table_name FROM information_schema.tables "
               "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE' ORDER BY table_name")
    return [t for t in _query(sql) if t.lower() not in MIGRATION_HISTORY_TABLES]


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
