from __future__ import annotations

import os
import subprocess

from launcher.db_backup.settings import MIGRATION_HISTORY_TABLES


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
