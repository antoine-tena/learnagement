"""Tests du compte MySQL dédié à l'API et de la migration des .env existants."""

import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from launcher import db, env


def test_ensure_api_user_grants_minimal_privileges_as_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "docker")
    monkeypatch.setenv("MYSQL_SERVER", "learnagement_data_mysql_test")
    monkeypatch.setenv("MYSQL_DB", "learnagement")
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "root-secret")
    monkeypatch.setenv("MYSQL_API_USER_LOGIN", "learnagement_api")
    monkeypatch.setenv("MYSQL_API_USER_PASSWORD", "api-secret")

    calls: list[tuple[list[str], dict[str, Any]]] = []

    def fake_run(command: list[str], **kwargs: Any) -> SimpleNamespace:
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    db.ensure_api_user()

    assert len(calls) == 1
    command, kwargs = calls[0]
    assert command[command.index("-u") + 1] == "root"
    assert kwargs["env"]["MYSQL_PWD"] == "root-secret"
    assert "api-secret" not in " ".join(command)
    sql = kwargs["input"]
    assert "CREATE USER IF NOT EXISTS 'learnagement_api'@'%'" in sql
    assert "REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'learnagement_api'@'%'" in sql
    assert (
        "GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON `learnagement`.* "
        "TO 'learnagement_api'@'%'" in sql
    )


def test_add_missing_api_mysql_user_updates_existing_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("ENV=prod\nMYSQL_USER_LOGIN=learnagement\n", encoding="utf-8")
    monkeypatch.setattr(env, "ENV_FILE", env_file)

    env.add_missing_api_mysql_user()
    loaded = env.load_env_file(env_file)
    assert loaded["ENV"] == "prod"
    assert loaded["MYSQL_USER_LOGIN"] == "learnagement"
    assert loaded["MYSQL_API_USER_LOGIN"] == "learnagement_api"
    assert len(loaded["MYSQL_API_USER_PASSWORD"]) == 64

    # Idempotent : un second appel ne change rien.
    before = env_file.read_text(encoding="utf-8")
    env.add_missing_api_mysql_user()
    assert env_file.read_text(encoding="utf-8") == before
