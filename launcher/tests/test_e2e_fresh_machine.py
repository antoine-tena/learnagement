"""Le mode E2E sur une machine neuve (runner de CI) : ni certificats ni .env préexistants."""

import logging
import os
import subprocess
from pathlib import Path

import pytest

from launcher import db, docker, e2e, instance, startup

CERT_PATHS = [
    Path("deploy/certs/internal/cert.pem"),
    Path("deploy/certs/internal/key.pem"),
    Path("deploy/certs/external/cert.pem"),
    Path("deploy/certs/external/key.pem"),
]


@pytest.fixture
def fresh_instance(instance_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Tout ce qui touche à podman, à la base et au navigateur est remplacé ; le reste est réel."""
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setattr(instance, "is_running", lambda: False)
    for sub_dir in ("app/api", "app/dashboards", "app/web", "database/migrations"):
        (instance_dir / sub_dir).mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(db, "DATA_DIR", instance_dir / "database/data")
    monkeypatch.setattr(db, "INIT_DIR", instance_dir / "database/docker-entrypoint-initdb.d")
    monkeypatch.setattr(db, "SQL_DIR", instance_dir / "database/migrations")
    monkeypatch.setattr(db, "prepare_initial_data", lambda: None)
    monkeypatch.setattr(e2e, "generate_traefik_local_cert", lambda: None)
    monkeypatch.setattr(e2e.compose, "write_compose_file", lambda _: None)

    async def no_wait() -> None:
        return None

    monkeypatch.setattr(db, "migrate_and_seed", no_wait)
    monkeypatch.setattr(startup, "prepare_stack", no_wait)
    monkeypatch.setattr(e2e, "_run_playwright", lambda *args: None)
    monkeypatch.setattr(e2e.subprocess, "run", lambda *args, **kwargs: None)
    return instance_dir


def test_certificates_exist_before_the_containers_start_then_go_away(
    fresh_instance: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen_at_start: list[bool] = []
    monkeypatch.setattr(
        docker, "compose_up", lambda _: seen_at_start.extend(path.is_file() for path in CERT_PATHS)
    )
    e2e.run_e2e("local")
    assert seen_at_start == [True] * len(CERT_PATHS)
    assert not any(path.exists() for path in CERT_PATHS)


def test_certificates_of_the_machine_are_left_alone(
    fresh_instance: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for path in CERT_PATHS:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("certificat de la machine", encoding="utf-8")
    monkeypatch.setattr(docker, "compose_up", lambda _: None)
    e2e.run_e2e("local")
    assert all(path.read_text("utf-8") == "certificat de la machine" for path in CERT_PATHS)


def test_a_failed_start_shows_the_container_logs(
    fresh_instance: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    commands: list[list[str]] = []
    monkeypatch.setattr(e2e.subprocess, "run", lambda command, **_: commands.append(command))

    def failing_up(options: list[str]) -> None:
        raise subprocess.CalledProcessError(1, "compose up")

    monkeypatch.setattr(docker, "compose_up", failing_up)
    with caplog.at_level(logging.INFO), pytest.raises(subprocess.CalledProcessError):
        e2e.run_e2e("local")
    actions = [command[len(docker.compose_command()) :] for command in commands]
    assert actions[0][0] == "logs"
    assert actions[-1][0] == "down"
