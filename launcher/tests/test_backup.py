"""Tests de la sauvegarde incrémentale et chiffrée (deploy/backup/backup.sh)."""

from __future__ import annotations

import http.server
import os
import socket
import subprocess
import threading
from pathlib import Path
from urllib.parse import parse_qs

import pytest

from launcher import env as launcher_env
from launcher.tests.conftest import ROOT, Generator

BACKUP_SCRIPT = ROOT / "deploy" / "backup" / "backup.sh"


def _dir_size(path: Path) -> int:
    return sum(file.stat().st_size for file in path.rglob("*") if file.is_file())


def _write_fake_mysqldump(bin_dir: Path, payload: str) -> None:
    script = bin_dir / "mysqldump"
    data_file = bin_dir / "dump.sql"
    data_file.write_text(payload, encoding="utf-8")
    script.write_text(f"#!/usr/bin/env bash\ncat '{data_file}'\n", encoding="utf-8")
    script.chmod(0o755)


def _deterministic_sql(rows: int = 2500) -> str:
    """Génère un dump SQL déterministe peu compressible (~200 Ko)."""
    lines = ["CREATE TABLE t (id INT PRIMARY KEY, payload VARCHAR(128));"]
    for index in range(rows):
        token = f"{(index * 2654435761) & 0xFFFFFFFF:08x}{(index * 1597334677) & 0xFFFFFFFF:08x}"
        lines.append(f"INSERT INTO t VALUES ({index}, '{token}_{index:06d}_{token[::-1]}');")
    return "\n".join(lines) + "\n"


def _backup_env(tmp_path: Path, bin_dir: Path, **overrides: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    env.update(
        {
            "BACKUP": "true",
            "BACKUP_DIRECTORY": str(tmp_path / "backup"),
            "STATE_DIRECTORY": str(tmp_path / "state"),
            "BACKUP_PASSWORD": "test-backup-password",
            "MYSQL_SERVER": "127.0.0.1",
            "MYSQL_DB": "learnagement",
            "MYSQL_USER_LOGIN": "learnagement",
            "MYSQL_USER_PASSWORD": "mysql-secret-value",
        }
    )
    return env | overrides


def _unused_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_second_backup_of_unchanged_db_adds_less_than_five_percent(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_fake_mysqldump(bin_dir, _deterministic_sql())

    backup_dir = tmp_path / "backup"
    backup_dir.mkdir()
    (tmp_path / "state").mkdir()
    env = _backup_env(tmp_path, bin_dir)

    first = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert first.returncode == 0, first.stderr + first.stdout
    size_after_first = _dir_size(backup_dir)
    assert size_after_first > 0

    second = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert second.returncode == 0, second.stderr + second.stdout
    size_after_second = _dir_size(backup_dir)

    growth = size_after_second - size_after_first
    assert growth < 0.05 * size_after_first, (
        f"2e sauvegarde trop grosse : +{growth} o sur {size_after_first} o"
    )


def test_unreachable_repository_sets_unhealthy_calls_alert_and_records_last_error(
    tmp_path: Path,
) -> None:
    received: list[str] = []

    class AlertHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8")
            received.append(parse_qs(body).get("message", [""])[0])
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), AlertHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        _write_fake_mysqldump(bin_dir, _deterministic_sql(10))
        (tmp_path / "state").mkdir()
        dead_port = _unused_port()
        env = _backup_env(
            tmp_path,
            bin_dir,
            BACKUP_REPOSITORY=f"rest:http://127.0.0.1:{dead_port}/repo",
            BACKUP_ALERT_URL=f"http://127.0.0.1:{server.server_port}/alert",
            BACKUP_CONNECT_TIMEOUT="3",
        )

        result = subprocess.run(
            ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
        )
        assert result.returncode != 0
        assert (tmp_path / "state" / "last_error").is_file()
        assert received and received[0].startswith("Learnagement : ")
        assert "test-backup-password" not in result.stdout + result.stderr
        assert "mysql-secret-value" not in result.stdout + result.stderr

        health = subprocess.run(
            ["bash", str(BACKUP_SCRIPT), "health"], env=env, capture_output=True, text=True
        )
        assert health.returncode != 0
    finally:
        server.shutdown()
        server.server_close()


def test_wrong_backup_password_fails_with_nothing_plaintext(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sql = _deterministic_sql(50)
    _write_fake_mysqldump(bin_dir, sql)
    backup_dir = tmp_path / "backup"
    backup_dir.mkdir()
    (tmp_path / "state").mkdir()

    ok = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"],
        env=_backup_env(tmp_path, bin_dir),
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0, ok.stderr + ok.stdout

    bad = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"],
        env=_backup_env(tmp_path, bin_dir, BACKUP_PASSWORD="wrong-password"),
        capture_output=True,
        text=True,
    )
    assert bad.returncode != 0
    assert (tmp_path / "state" / "last_error").is_file()
    for stored in backup_dir.rglob("*"):
        if stored.is_file():
            content = stored.read_bytes()
            assert b"CREATE TABLE t" not in content
            assert b"INSERT INTO t" not in content


def test_restore_from_restic_snapshot_recovers_exact_sql(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sql = _deterministic_sql(100)
    _write_fake_mysqldump(bin_dir, sql)
    (tmp_path / "backup").mkdir()
    (tmp_path / "state").mkdir()
    env = _backup_env(tmp_path, bin_dir)

    backup = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert backup.returncode == 0, backup.stderr + backup.stdout

    restored = subprocess.run(
        ["restic", "dump", "latest", "/learnagement.sql"],
        env=env
        | {"RESTIC_REPOSITORY": env["BACKUP_DIRECTORY"], "RESTIC_PASSWORD": env["BACKUP_PASSWORD"]},
        capture_output=True,
        text=True,
    )
    assert restored.returncode == 0, restored.stderr
    assert restored.stdout == sql


def test_weekly_check_failure_marks_backup_failed(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_fake_mysqldump(bin_dir, _deterministic_sql(20))
    backup_dir = tmp_path / "backup"
    backup_dir.mkdir()
    (tmp_path / "state").mkdir()
    env = _backup_env(tmp_path, bin_dir, BACKUP_CHECK_INTERVAL_SECONDS="0")

    ok = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert ok.returncode == 0, ok.stderr + ok.stdout
    assert (tmp_path / "state" / "last_check").is_file()

    # Corrompt un fichier de données pour faire échouer `restic check`
    pack_files = list((backup_dir / "data").rglob("*"))
    target_pack = next(path for path in pack_files if path.is_file())
    target_pack.chmod(0o600)
    target_pack.write_bytes(b"corrupted")

    failed = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert failed.returncode != 0
    assert (tmp_path / "state" / "last_error").is_file()


def test_deprecated_variables_emit_warnings(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_fake_mysqldump(bin_dir, _deterministic_sql(10))
    (tmp_path / "backup").mkdir()
    (tmp_path / "state").mkdir()
    env = _backup_env(
        tmp_path,
        bin_dir,
        BACKUP_OFFSITE="true",
        BACKUP_OFFSITE_DIRECTORY="/mnt/old-offsite",
        BACKUP_RETENTION_DAYS="30",
    )

    result = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr + result.stdout
    for var in ("BACKUP_OFFSITE", "BACKUP_OFFSITE_DIRECTORY", "BACKUP_RETENTION_DAYS"):
        assert var in result.stdout


def test_launcher_generates_and_backfills_backup_password(
    generate: Generator, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = generate("prod")["BACKUP_PASSWORD"]
    second = generate("prod")["BACKUP_PASSWORD"]
    assert len(bytes.fromhex(first)) == 32
    assert first != second

    env_path = tmp_path / ".env"
    monkeypatch.setattr(launcher_env, "ENV_FILE", env_path)
    env_path.write_text("INSTANCE_NAME=prod\n", encoding="utf-8")
    launcher_env.add_missing_backup_password()
    loaded = launcher_env.load_env_file(env_path)["BACKUP_PASSWORD"]
    assert len(bytes.fromhex(loaded)) == 32

    launcher_env.add_missing_backup_password()
    assert launcher_env.load_env_file(env_path)["BACKUP_PASSWORD"] == loaded


def test_backup_restore_subcommand_reloads_flyway_schema_history(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sql = (
        "CREATE TABLE `flyway_schema_history` (`installed_rank` INT PRIMARY KEY);\n"
        "INSERT INTO `flyway_schema_history` VALUES (1);\n"
    )
    _write_fake_mysqldump(bin_dir, sql)
    received_sql = tmp_path / "restored.sql"
    mysql_mock = bin_dir / "mysql"
    mysql_mock.write_text(f"#!/usr/bin/env bash\ncat > '{received_sql}'\n", encoding="utf-8")
    mysql_mock.chmod(0o755)

    (tmp_path / "backup").mkdir()
    (tmp_path / "state").mkdir()
    env = _backup_env(tmp_path, bin_dir)

    ok = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert ok.returncode == 0, ok.stderr + ok.stdout

    restored = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "restore"], env=env, capture_output=True, text=True
    )
    assert restored.returncode == 0, restored.stderr + restored.stdout
    assert received_sql.read_text(encoding="utf-8") == sql
