"""Le socket du moteur de conteneurs : où il est, et quoi dire quand il manque."""

import subprocess
from pathlib import Path
from typing import Any

import pytest

from launcher import docker


class FakeRun:
    """`podman info` ou `docker` simulé : la sortie, sans lancer de moteur."""

    def __init__(self, stdout: str) -> None:
        self.stdout = stdout

    def __call__(self, *args: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 0, stdout=self.stdout)


def test_the_podman_socket_comes_from_podman_info(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "/usr/bin/podman")
    monkeypatch.setattr(
        docker.subprocess, "run", FakeRun("/run/user/4242/podman/podman.sock true\n")
    )
    assert docker.engine_socket_path() == "/run/user/4242/podman/podman.sock"


def test_a_stopped_podman_socket_says_how_to_start_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "/usr/bin/podman")
    monkeypatch.setattr(
        docker.subprocess, "run", FakeRun("/run/user/4242/podman/podman.sock false")
    )
    with pytest.raises(docker.ContainerSocketError, match="systemctl --user enable --now"):
        docker.engine_socket_path()


def test_a_directory_at_podman_socket_path_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_sock = tmp_path / "podman.sock"
    fake_sock.mkdir()
    monkeypatch.setenv("DOCKER_COMMAND", "/usr/bin/podman")
    monkeypatch.setattr(docker.subprocess, "run", FakeRun(f"{fake_sock} true\n"))
    with pytest.raises(docker.ContainerSocketError, match="n'est pas un socket Unix"):
        docker.engine_socket_path()


def test_the_docker_socket_is_the_default_or_docker_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "docker")
    monkeypatch.delenv("DOCKER_HOST", raising=False)
    assert docker.engine_socket_path() == "/var/run/docker.sock"
    monkeypatch.setenv("DOCKER_HOST", "unix:///home/dev/docker.sock")
    assert docker.engine_socket_path() == "/home/dev/docker.sock"
