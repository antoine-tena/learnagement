"""Client base de données dans le conteneur : MySQL 8.4 (défaut) ou PostgreSQL 17."""

import os
import subprocess

from launcher.docker import docker_command

ROOT_LOGIN = "root"
ENGINE_MYSQL = "mysql"
ENGINE_POSTGRES = "postgres"
SUPPORTED_DB_ENGINES = frozenset({ENGINE_MYSQL, ENGINE_POSTGRES})


def db_engine() -> str:
    """Retourne le moteur configuré (`mysql` par défaut, ou `postgres`)."""
    engine = os.environ.get("DB_ENGINE", ENGINE_MYSQL).strip().lower() or ENGINE_MYSQL
    if engine not in SUPPORTED_DB_ENGINES:
        raise ValueError(f"Moteur DB_ENGINE non supporté : {engine!r}")
    return engine


def is_postgres() -> bool:
    return db_engine() == ENGINE_POSTGRES


def mysql_container() -> str:
    return os.environ["MYSQL_SERVER"]


def postgres_container() -> str:
    return os.environ["POSTGRES_SERVER"]


def db_container() -> str:
    return postgres_container() if is_postgres() else mysql_container()


def client_env(password_variable: str = "MYSQL_USER_PASSWORD") -> dict[str, str]:
    """L'environnement du client : `podman exec -e MYSQL_PWD` y lit le mot de passe."""
    return {**os.environ, "MYSQL_PWD": os.environ[password_variable]}


def postgres_env(password_variable: str = "POSTGRES_PASSWORD") -> dict[str, str]:
    """L'environnement du client PostgreSQL : `PGPASSWORD` passé sans l'exposer dans ps."""
    return {**os.environ, "PGPASSWORD": os.environ[password_variable]}


def exec_in_mysql() -> list[str]:
    return [*docker_command(), "exec", "-i", "-e", "MYSQL_PWD", mysql_container()]


def exec_in_postgres() -> list[str]:
    return [*docker_command(), "exec", "-i", "-e", "PGPASSWORD", postgres_container()]


def run_mysql(sql: str, *, is_root: bool = False, with_db: bool = True) -> str:
    """Exécute du SQL via `mysql` dans le conteneur ; le SQL passe sur stdin."""
    user = ROOT_LOGIN if is_root else os.environ["MYSQL_USER_LOGIN"]
    password_var = "MYSQL_ROOT_PASSWORD" if is_root else "MYSQL_USER_PASSWORD"
    command = [
        *exec_in_mysql(),
        "mysql",
        "-h",
        "127.0.0.1",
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
        env=client_env(password_var),
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def run_postgres(sql: str, *, with_db: bool = True) -> str:
    """Exécute du SQL via `psql` dans le conteneur ; le SQL passe sur stdin."""
    command = [
        *exec_in_postgres(),
        "psql",
        "-h",
        "127.0.0.1",
        "-U",
        os.environ["POSTGRES_USER"],
        "-v",
        "ON_ERROR_STOP=1",
        "-t",
        "-A",
        "-F",
        "\t",
    ]
    if with_db:
        command.extend(["-d", os.environ["POSTGRES_DB"]])
    result = subprocess.run(
        command,
        input=sql,
        capture_output=True,
        text=True,
        env=postgres_env(),
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def query_rows(sql: str, *, is_root: bool = False) -> list[list[str]]:
    output = run_postgres(sql) if is_postgres() else run_mysql(sql, is_root=is_root)
    return [line.split("\t") for line in output.splitlines() if line]


def execute_sql(sql: str, *, is_root: bool = False) -> None:
    if is_postgres():
        run_postgres(sql)
    else:
        run_mysql(sql, is_root=is_root)
