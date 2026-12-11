"""La base de l'instance : fichiers d'initialisation, administrateur, sauvegardes."""

import asyncio
import logging
import os
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from launcher.config import GREEN, NC, RED
from launcher.docker import docker_command
from launcher.fake_data.install import offer_fake_data
from launcher.secondary_keys import sync_secondary_key_views as _sync_views

logger = logging.getLogger(__name__)

DB_DIR = Path("database")
INIT_DIR = DB_DIR / "docker-entrypoint-initdb.d"
SQL_DIR = DB_DIR / "migrations"
DATA_DIR = DB_DIR / "data"
INITIAL_ALEMBIC_REVISION = "0001"
ALEMBIC_BIN = "/opt/docker_venv/bin/alembic"
TRANSIENT_ERRORS = ("doesn't exist", "unknown database", "can't connect", "access denied")
STRUCTURE_OPTIONS = ("--skip-comments", "--no-tablespaces")
ROOT_LOGIN = "root"
DUMP_OPTIONS = (*STRUCTURE_OPTIONS, "--ignore-views", "--skip-extended-insert")

password_hash = PasswordHash((BcryptHasher(),))


def mysql_container() -> str:
    return os.environ["MYSQL_SERVER"]


def _client_env(password_variable: str = "MYSQL_USER_PASSWORD") -> dict[str, str]:
    """L'environnement du client : `podman exec -e MYSQL_PWD` y lit le mot de passe."""
    return {**os.environ, "MYSQL_PWD": os.environ[password_variable]}


def _exec_in_mysql() -> list[str]:
    return [*docker_command(), "exec", "-i", "-e", "MYSQL_PWD", mysql_container()]


def _sql_quote(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def _sql_ident(name: str) -> str:
    return "`" + name.replace("`", "``") + "`"


def _run_mysql(sql: str, *, is_root: bool = False, with_db: bool = True) -> str:
    """Exécute du SQL via `mysql` dans le conteneur ; le SQL passe sur stdin."""
    user = ROOT_LOGIN if is_root else os.environ["MYSQL_USER_LOGIN"]
    password_var = "MYSQL_ROOT_PASSWORD" if is_root else "MYSQL_USER_PASSWORD"
    command = [
        *_exec_in_mysql(),
        "mysql",
        "--default-character-set=utf8mb4",
        "-u",
        user,
        "-N",
        "-B",
    ]
    if with_db:
        command.append(os.environ["MYSQL_DB"])
    result = subprocess.run(
        command,
        input=sql,
        capture_output=True,
        text=True,
        env=_client_env(password_var),
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def _query_rows(sql: str) -> list[list[str]]:
    output = _run_mysql(sql)
    return [line.split("\t") for line in output.splitlines() if line]


def _execute_sql(sql: str) -> None:
    _run_mysql(sql)


def ensure_api_user() -> None:
    """Crée ou met à jour le compte MySQL restreint de l'API (DML + EXECUTE uniquement)."""
    api_user = _sql_quote(os.environ["MYSQL_API_USER_LOGIN"])
    api_password = _sql_quote(os.environ["MYSQL_API_USER_PASSWORD"])
    database = _sql_ident(os.environ["MYSQL_DB"])
    sql = "\n".join(
        [
            f"CREATE USER IF NOT EXISTS {api_user}@'%' IDENTIFIED BY {api_password};",
            f"ALTER USER {api_user}@'%' IDENTIFIED BY {api_password};",
            f"REVOKE ALL PRIVILEGES, GRANT OPTION FROM {api_user}@'%';",
            f"GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON {database}.* TO {api_user}@'%';",
            "FLUSH PRIVILEGES;",
        ]
    )
    _run_mysql(sql, is_root=True, with_db=False)
    logger.info("%sAPI MySQL user ready%s", GREEN, NC)


def sync_secondary_key_views() -> None:
    """Crée ou met à jour les vues ExplicitSecondaryKs_* dans la base."""
    _sync_views(os.environ["MYSQL_DB"], _query_rows, _execute_sql)


def backend_container() -> str:
    return f"learnagement_backend_python_{os.environ['INSTANCE_NAME']}"


def prepare_init_files() -> None:
    """Prépare le dossier monté dans MySQL : les scripts VX.Y.Z__*.sql ne sont plus appliqués."""
    INIT_DIR.mkdir(exist_ok=True)


def _mysql_tables() -> set[str]:
    """Liste les tables existantes de la base cible."""
    result = subprocess.run(
        [
            *_exec_in_mysql(),
            "mysql",
            "-N",
            "-u",
            os.environ["MYSQL_USER_LOGIN"],
            os.environ["MYSQL_DB"],
            "-e",
            "SHOW TABLES",
        ],
        capture_output=True,
        text=True,
        env=_client_env(),
        check=True,
    )
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def _run_alembic(*args: str, max_retries: int = 10, retry_delay: int = 3) -> None:
    """Exécute Alembic dans le conteneur de l'API (attend que le venv soit prêt en dev)."""
    command = [*docker_command(), "exec", "-i", backend_container(), ALEMBIC_BIN, *args]
    last_error: subprocess.CalledProcessError | None = None
    for attempt in range(1, max_retries + 1):
        try:
            subprocess.run(command, check=True)
        except subprocess.CalledProcessError as error:
            last_error = error
            if attempt < max_retries:
                time.sleep(retry_delay)
        else:
            return
    raise RuntimeError(
        f"Échec d'Alembic ({' '.join(args)}) après {max_retries} tentatives"
    ) from last_error


def migrate_database() -> None:
    """Marque une base existante à la révision de départ si besoin, puis applique upgrade head."""
    tables = _mysql_tables()
    if tables and "alembic_version" not in tables:
        logger.info(
            "%sBase existante détectée sans alembic_version : marquage à %s%s",
            GREEN,
            INITIAL_ALEMBIC_REVISION,
            NC,
        )
        _run_alembic("stamp", INITIAL_ALEMBIC_REVISION)
    logger.info("%sApplication des migrations Alembic (upgrade head)%s", GREEN, NC)
    _run_alembic("upgrade", "head")


def prepare_initial_data() -> None:
    """Demande les données initiales au premier lancement, puis les copie pour MySQL."""
    if DATA_DIR.exists():
        logger.info("%sData already exist in 'database/data'!%s", GREEN, NC)
    else:
        DATA_DIR.mkdir()
        offer_fake_data(DATA_DIR, os.environ["ENV"])
    subprocess.run([sys.executable, "insertPrivateData.py"], cwd=DB_DIR, check=True)


def create_administrator() -> None:
    """Crée le compte administrateur ; un compte déjà présent n'est pas une erreur."""
    hashed = password_hash.hash(os.environ["LEARNAGEMENT_ADMINISTRATOR_PASSWORD"])
    request = (
        "INSERT INTO `LNM_administratif`"
        "(`id_administratif`, `nom`, `prenom`, `mail`, `login`, `password`, `password_updated`) "
        "VALUES(NULL, 'Administrator', 'Administrator', 'administrator@lnm.fr', NULL, "
        f"'{hashed}', '0')"
    )
    result = subprocess.run(
        [
            *_exec_in_mysql(),
            "mysql",
            "-u",
            os.environ["MYSQL_USER_LOGIN"],
            os.environ["MYSQL_DB"],
            "-e",
            request,
        ],
        capture_output=True,
        text=True,
        env=_client_env(),
        check=False,
    )
    if result.returncode == 0:
        logger.info("%sAdministrator added%s", GREEN, NC)
        return
    error = result.stderr.strip()
    if "1062" in error or "Duplicate entry" in error:
        logger.info("%sL'administrateur existe déjà, aucune action nécessaire.%s", GREEN, NC)
        return
    logger.info("%sAdd administrator: %s%s", RED, error, NC)
    raise RuntimeError(error)


async def wait_for_mysql_healthy(timeout: int = 300, poll_interval: int = 2) -> None:
    """Attend que le conteneur MySQL soit 'healthy' selon son healthcheck."""
    container = mysql_container()
    command = [*docker_command(), "inspect", "--format={{.State.Health.Status}}", container]
    elapsed = 0
    while elapsed < timeout:
        result = await asyncio.to_thread(
            subprocess.run, command, capture_output=True, text=True, check=False
        )
        status = result.stdout.strip()
        logger.info("%s health: %r", container, status)
        if status == "healthy":
            return
        if status == "unhealthy":
            raise RuntimeError(f"Le conteneur {container} est en état 'unhealthy'")
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval
    raise TimeoutError(f"Timeout : {container} n'est pas devenu 'healthy' après {timeout}s")


async def _with_retry(
    action: Callable[[], None],
    label: str,
    max_retries: int = 10,
    retry_delay: int = 3,
) -> None:
    """Réessaie une opération MySQL tant que la base répond par une erreur transitoire."""
    last_error: RuntimeError | None = None
    for attempt in range(1, max_retries + 1):
        logger.info("%s", label)
        try:
            await asyncio.to_thread(action)
        except RuntimeError as error:
            if not any(known in str(error).lower() for known in TRANSIENT_ERRORS):
                raise
            last_error = error
            if attempt < max_retries:
                await asyncio.sleep(retry_delay)
        else:
            return
    raise RuntimeError(
        f"Échec ({label}) après {max_retries} tentatives. Dernière erreur : {last_error}"
    )


async def ensure_api_user_with_retry(max_retries: int = 10, retry_delay: int = 3) -> None:
    await _with_retry(
        ensure_api_user,
        "Configuration du compte MySQL de l'API",
        max_retries=max_retries,
        retry_delay=retry_delay,
    )


async def sync_secondary_key_views_with_retry(max_retries: int = 10, retry_delay: int = 3) -> None:
    await _with_retry(
        sync_secondary_key_views,
        "Mise à jour des vues ExplicitSecondaryKs",
        max_retries=max_retries,
        retry_delay=retry_delay,
    )


async def create_administrator_with_retry(max_retries: int = 10, retry_delay: int = 3) -> None:
    """Réessaie tant que la base répond par une erreur transitoire de démarrage."""
    await _with_retry(
        create_administrator,
        "Tentative d'ajout de l'Administrateur",
        max_retries=max_retries,
        retry_delay=retry_delay,
    )


def _dump(
    target: Path,
    *options: str,
    base: tuple[str, ...] = DUMP_OPTIONS,
    is_root: bool = False,
) -> None:
    """mysqldump dans `target`, écrit d'un coup : jamais de sauvegarde à moitié écrite."""
    part = target.with_name(target.name + ".part")
    try:
        with part.open("wb") as file:
            subprocess.run(
                [
                    *_exec_in_mysql(),
                    "mysqldump",
                    "-u",
                    ROOT_LOGIN if is_root else os.environ["MYSQL_USER_LOGIN"],
                    *base,
                    *options,
                    os.environ["MYSQL_DB"],
                ],
                stdout=file,
                env=_client_env("MYSQL_ROOT_PASSWORD" if is_root else "MYSQL_USER_PASSWORD"),
                check=True,
            )
        part.replace(target)
    finally:
        part.unlink(missing_ok=True)


def backup(folder: Path) -> None:
    """Sauvegarde séparément la structure, les données et les triggers."""
    logger.info("%sBackUp DB%s", GREEN, NC)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f")
    subprocess.run(
        [*docker_command(), "exec", "-i", mysql_container(), "mysqld", "--version"],
        check=True,
    )
    _dump(folder / f"0_struct_{stamp}.sql", "--no-data", "--skip-triggers")
    _dump(folder / f"5_data_{stamp}.sql", "--no-create-info", "--skip-triggers")
    _dump(folder / f"99_trigger_{stamp}.sql", "--no-create-info", "--no-data")


def extract_structure(target: Path) -> None:
    """La structure seule (tables et leurs commentaires, vues, routines, triggers), sans données.

    En root : les migrations créent les routines en root, l'utilisateur de l'app ne les lit pas.
    """
    logger.info("%sStructure DB%s -> %s", GREEN, NC, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    _dump(target, "--no-data", "--routines", base=STRUCTURE_OPTIONS, is_root=True)
