"""Tests du lanceur pour la bascule vers Alembic (stamp + upgrade head)."""

import subprocess
from pathlib import Path
from typing import Any

import pytest

from launcher import db


def test_prepare_init_files_does_not_copy_sql_migrations(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    init_dir = tmp_path / "docker-entrypoint-initdb.d"
    monkeypatch.setattr(db, "INIT_DIR", init_dir)
    db.prepare_init_files()
    assert init_dir.is_dir()
    assert list(init_dir.iterdir()) == []


def test_migrate_database_stamps_existing_db_without_alembic_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "docker")
    monkeypatch.setenv("INSTANCE_NAME", "test")
    monkeypatch.setenv("MYSQL_SERVER", "learnagement_data_mysql_test")
    monkeypatch.setenv("MYSQL_USER_LOGIN", "learnagement")
    monkeypatch.setenv("MYSQL_USER_PASSWORD", "secret")
    monkeypatch.setenv("MYSQL_DB", "learnagement")

    calls: list[list[str]] = []

    def fake_run(command: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        if "mysql" in command:
            return subprocess.CompletedProcess(
                command, 0, stdout="LNM_etudiant\nLNM_stage\n", stderr=""
            )
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    db.migrate_database()

    alembic_calls = [cmd[-2:] for cmd in calls if db.ALEMBIC_BIN in cmd]
    assert alembic_calls == [["stamp", db.INITIAL_ALEMBIC_REVISION], ["upgrade", "head"]]


def test_migrate_database_skips_stamp_on_empty_or_already_stamped_db(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "docker")
    monkeypatch.setenv("INSTANCE_NAME", "test")
    monkeypatch.setenv("MYSQL_SERVER", "learnagement_data_mysql_test")
    monkeypatch.setenv("MYSQL_USER_LOGIN", "learnagement")
    monkeypatch.setenv("MYSQL_USER_PASSWORD", "secret")
    monkeypatch.setenv("MYSQL_DB", "learnagement")

    for tables_output in ("", "LNM_etudiant\nalembic_version\n"):
        calls: list[list[str]] = []

        def fake_run(
            command: list[str],
            _out: str = tables_output,
            _calls: list[list[str]] = calls,
            **_kwargs: Any,
        ) -> subprocess.CompletedProcess[str]:
            _calls.append(command)
            if "mysql" in command:
                return subprocess.CompletedProcess(command, 0, stdout=_out, stderr="")
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        monkeypatch.setattr(subprocess, "run", fake_run)
        db.migrate_database()

        alembic_calls = [cmd[-2:] for cmd in calls if db.ALEMBIC_BIN in cmd]
        assert alembic_calls == [["upgrade", "head"]]
