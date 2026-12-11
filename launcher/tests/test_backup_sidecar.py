"""Tests T-97 : étiquetage Flyway, destinations BACKUP_REPOSITORY et restauration par étapes."""

from __future__ import annotations

import http.server
import json
import os
import socket
import subprocess
import threading
from pathlib import Path
from urllib.parse import parse_qs

import pytest

from launcher import backup_restore
from launcher.tests.conftest import ROOT

BACKUP_SCRIPT = ROOT / "deploy" / "backup" / "backup.sh"
SAMPLE_SQL = "CREATE TABLE t (id INT PRIMARY KEY);\nINSERT INTO t VALUES (1);\n"
BACKUP_SECRET = "backup-repo-secret-value"
MYSQL_SECRET = "mysql-user-secret-value"


def _write_exec(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


def _setup_fakes(tmp_path: Path, *, schema_version: str | None = "0.4.6") -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    dump_file = bin_dir / "dump.sql"
    dump_file.write_text(SAMPLE_SQL, encoding="utf-8")
    _write_exec(bin_dir / "mysqldump", f"#!/usr/bin/env bash\ncat '{dump_file}'\n")
    if schema_version is None:
        _write_exec(bin_dir / "mysql", "#!/usr/bin/env bash\nexit 1\n")
    else:
        _write_exec(
            bin_dir / "mysql",
            f'#!/usr/bin/env bash\nif [[ "$*" == *flyway_schema_history* ]]; then '
            f"printf '%s\\n' '{schema_version}'; fi\n",
        )
    return bin_dir


def _env(tmp_path: Path, bin_dir: Path, **overrides: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    env.update(
        {
            "BACKUP": "true",
            "BACKUP_DIRECTORY": str(tmp_path / "backup"),
            "STATE_DIRECTORY": str(tmp_path / "state"),
            "BACKUP_PASSWORD": BACKUP_SECRET,
            "MYSQL_SERVER": "127.0.0.1",
            "MYSQL_DB": "learnagement",
            "MYSQL_USER_LOGIN": "learnagement",
            "MYSQL_USER_PASSWORD": MYSQL_SECRET,
        }
    )
    return env | overrides


def _unused_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_backup_tags_snapshot_with_flyway_schema_version(tmp_path: Path) -> None:
    bin_dir = _setup_fakes(tmp_path, schema_version="0.4.6")
    (tmp_path / "backup").mkdir()
    (tmp_path / "state").mkdir()
    env = _env(tmp_path, bin_dir)

    res = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr + res.stdout

    snaps = subprocess.run(
        ["restic", "snapshots", "latest", "--json"],
        env=env | {"RESTIC_REPOSITORY": env["BACKUP_DIRECTORY"], "RESTIC_PASSWORD": BACKUP_SECRET},
        capture_output=True,
        text=True,
        check=True,
    )
    tags = json.loads(snaps.stdout)[0]["tags"]
    assert "schema:0.4.6" in tags
    assert "learnagement" in tags
    assert backup_restore.parse_snapshot_schema_version(snaps.stdout) == "0.4.6"

    ver = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "schema-version", "latest"],
        env=env,
        capture_output=True,
        text=True,
    )
    assert ver.returncode == 0, ver.stderr
    assert ver.stdout.strip() == "0.4.6"


def test_backup_falls_back_to_unknown_when_flyway_table_absent(tmp_path: Path) -> None:
    bin_dir = _setup_fakes(tmp_path, schema_version=None)
    (tmp_path / "backup").mkdir()
    (tmp_path / "state").mkdir()
    env = _env(tmp_path, bin_dir)

    res = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr + res.stdout
    assert "flyway_schema_history" in res.stdout
    assert "schema:unknown" in res.stdout

    ver = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "schema-version"], env=env, capture_output=True, text=True
    )
    assert ver.returncode == 0
    assert ver.stdout.strip() == "unknown"


def test_backup_repository_local_override_and_dump(tmp_path: Path) -> None:
    bin_dir = _setup_fakes(tmp_path, schema_version="0.4.5")
    custom_repo = tmp_path / "mounted-repo"
    custom_repo.mkdir()
    (tmp_path / "state").mkdir()
    env = _env(tmp_path, bin_dir, BACKUP_REPOSITORY=str(custom_repo))

    res = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr + res.stdout
    assert (custom_repo / "config").is_file()

    dumped = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "dump", "latest"], env=env, capture_output=True, text=True
    )
    assert dumped.returncode == 0, dumped.stderr
    assert dumped.stdout == SAMPLE_SQL


@pytest.mark.parametrize(
    "forbidden_repo",
    [
        "ftp://user:FTP_CLEAR_SECRET@backup.example.org/repo",
        "FTP://user:FTP_CLEAR_SECRET@backup.example.org/repo",
        "rclone::ftp,host=backup.example.org,pass=FTP_CLEAR_SECRET:repo",
        "scp:user@backup.example.org:/srv/repo",
    ],
)
def test_backup_rejects_ftp_and_scp_without_leaking_credentials(
    tmp_path: Path, forbidden_repo: str
) -> None:
    bin_dir = _setup_fakes(tmp_path)
    (tmp_path / "state").mkdir()
    env = _env(tmp_path, bin_dir, BACKUP_REPOSITORY=forbidden_repo)

    res = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert res.returncode != 0
    combined = res.stdout + res.stderr + (tmp_path / "state" / "last_error").read_text("utf-8")
    assert "FTP_CLEAR_SECRET" not in combined
    assert "backup.example.org" not in combined

    health = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "health"], env=env, capture_output=True, text=True
    )
    assert health.returncode != 0


def _start_alert_server() -> tuple[http.server.HTTPServer, list[str]]:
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
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, received


def test_unreachable_destination_triggers_red_health_and_alert_without_secrets(
    tmp_path: Path,
) -> None:
    server, received = _start_alert_server()
    try:
        bin_dir = _setup_fakes(tmp_path)
        (tmp_path / "state").mkdir()
        dead_port = _unused_port()
        repo_secret, webhook_secret = "URL_EMBEDDED_SECRET_987", "WEBHOOK_TOKEN_654"
        env = _env(
            tmp_path,
            bin_dir,
            BACKUP_REPOSITORY=f"rest:http://user:{repo_secret}@127.0.0.1:{dead_port}/repo",
            BACKUP_ALERT_URL=f"http://127.0.0.1:{server.server_port}/hook?token={webhook_secret}",
            BACKUP_CONNECT_TIMEOUT="3",
        )
        res = subprocess.run(
            ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
        )
        assert res.returncode != 0
        assert received and received[0].startswith("Learnagement : ")
        last_error = (tmp_path / "state" / "last_error").read_text(encoding="utf-8")
        surface = res.stdout + res.stderr + last_error + received[0]
        for secret in (BACKUP_SECRET, MYSQL_SECRET, repo_secret, webhook_secret):
            assert secret not in surface
        health = subprocess.run(
            ["bash", str(BACKUP_SCRIPT), "health"], env=env, capture_output=True, text=True
        )
        assert health.returncode != 0
    finally:
        server.shutdown()
        server.server_close()


def test_sftp_repository_scheme_is_accepted_and_fails_cleanly_when_unreachable(
    tmp_path: Path,
) -> None:
    bin_dir = _setup_fakes(tmp_path)
    (tmp_path / "state").mkdir()
    dead_port = _unused_port()
    env = _env(
        tmp_path,
        bin_dir,
        BACKUP_REPOSITORY=f"sftp://backup@127.0.0.1:{dead_port}/srv/repo",
        BACKUP_CONNECT_TIMEOUT="2",
    )
    res = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert res.returncode != 0
    last_error = (tmp_path / "state" / "last_error").read_text(encoding="utf-8")
    assert "interdit" not in last_error
    assert "dépôt restic inaccessible" in last_error
    health = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "health"], env=env, capture_output=True, text=True
    )
    assert health.returncode != 0


def test_validate_repository_url_accepts_safe_schemes_and_rejects_ftp() -> None:
    for valid in ("", "/backup", "sftp:backup@host:/srv/repo", "rclone:remote:learnagement"):
        backup_restore.validate_repository_url(valid)
    with pytest.raises(ValueError) as exc_info:
        backup_restore.validate_repository_url("ftp://user:SECRET_PASS@host/dir")
    assert "SECRET_PASS" not in str(exc_info.value)
    with pytest.raises(ValueError):
        backup_restore.validate_repository_url("scp:user@host:/dir")


def test_restore_snapshot_with_flyway_runs_staged_sequence() -> None:
    events: list[str] = []

    version = backup_restore.restore_snapshot_with_flyway(
        "snap-045",
        database="learnagement",
        read_schema_version=lambda snap: "0.4.5" if snap == "snap-045" else None,
        execute_sql=lambda sql: events.append(f"sql:{sql}"),
        load_dump=lambda snap: events.append(f"dump:{snap}"),
        run_flyway=lambda *args: events.append("flyway:" + " ".join(args)),
    )

    assert version == "0.4.5"
    assert events == [
        "sql:DROP DATABASE IF EXISTS `learnagement`; CREATE DATABASE `learnagement`;",
        "flyway:migrate -target=0.4.5",
        "dump:snap-045",
        "flyway:migrate",
    ]


def test_restore_snapshot_with_flyway_skips_target_when_untagged() -> None:
    events: list[str] = []

    version = backup_restore.restore_snapshot_with_flyway(
        "legacy-snap",
        database="learnagement",
        read_schema_version=lambda _snap: None,
        execute_sql=lambda sql: events.append(f"sql:{sql}"),
        load_dump=lambda snap: events.append(f"dump:{snap}"),
        run_flyway=lambda *args: events.append("flyway:" + " ".join(args)),
    )

    assert version is None
    assert events == [
        "sql:DROP DATABASE IF EXISTS `learnagement`; CREATE DATABASE `learnagement`;",
        "dump:legacy-snap",
        "flyway:migrate",
    ]
