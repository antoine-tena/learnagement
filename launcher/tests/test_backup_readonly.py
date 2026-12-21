"""Tests T-97 : commandes en lecture seule du sidecar de sauvegarde."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from launcher.tests.conftest import ROOT

BACKUP_SCRIPT = ROOT / "deploy" / "backup" / "backup.sh"


def _write_exec(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


def _env(tmp_path: Path, bin_dir: Path, repo: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    env.update(
        {
            "BACKUP": "true",
            "BACKUP_REPOSITORY": str(repo),
            "STATE_DIRECTORY": str(tmp_path / "state"),
            "BACKUP_PASSWORD": "readonly-test-password",
            "MYSQL_SERVER": "127.0.0.1",
            "MYSQL_DB": "learnagement",
            "MYSQL_USER_LOGIN": "learnagement",
            "MYSQL_USER_PASSWORD": "mysql-user-secret",
        }
    )
    return env


def test_schema_version_and_dump_do_not_init_empty_repository(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    repo = tmp_path / "empty-repo"
    (tmp_path / "state").mkdir()
    env = _env(tmp_path, bin_dir, repo)

    for cmd in ("schema-version", "dump", "restore"):
        res = subprocess.run(
            ["bash", str(BACKUP_SCRIPT), cmd, "latest"],
            env=env,
            capture_output=True,
            text=True,
        )
        assert res.returncode != 0
        assert res.stdout == ""
        assert "readonly-test-password" not in res.stderr
        assert not (repo / "config").exists()
        assert not (tmp_path / "state" / "last_error").exists()


def test_schema_version_fails_on_missing_snapshot(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_exec(bin_dir / "mysqldump", "#!/usr/bin/env bash\necho 'SELECT 1;'\n")
    _write_exec(bin_dir / "mysql", "#!/usr/bin/env bash\necho '0.4.6'\n")
    repo = tmp_path / "repo"
    repo.mkdir()
    (tmp_path / "state").mkdir()
    env = _env(tmp_path, bin_dir, repo)

    ok = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "once"], env=env, capture_output=True, text=True
    )
    assert ok.returncode == 0, ok.stderr + ok.stdout

    missing = subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "schema-version", "doesnotexist"],
        env=env,
        capture_output=True,
        text=True,
    )
    assert missing.returncode != 0
    assert missing.stdout == ""
    assert "introuvable" in missing.stderr
