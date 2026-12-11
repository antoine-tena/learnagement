"""Client MySQL dans le conteneur : exécution de requêtes et dumps via podman/docker."""

import os
import subprocess

from launcher.docker import docker_command

ROOT_LOGIN = "root"


def mysql_container() -> str:
    return os.environ["MYSQL_SERVER"]


def client_env(password_variable: str = "MYSQL_USER_PASSWORD") -> dict[str, str]:
    """L'environnement du client : `podman exec -e MYSQL_PWD` y lit le mot de passe."""
    return {**os.environ, "MYSQL_PWD": os.environ[password_variable]}


def exec_in_mysql() -> list[str]:
    return [*docker_command(), "exec", "-i", "-e", "MYSQL_PWD", mysql_container()]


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


def query_rows(sql: str, *, is_root: bool = False) -> list[list[str]]:
    output = run_mysql(sql, is_root=is_root)
    return [line.split("\t") for line in output.splitlines() if line]


def execute_sql(sql: str, *, is_root: bool = False) -> None:
    run_mysql(sql, is_root=is_root)
