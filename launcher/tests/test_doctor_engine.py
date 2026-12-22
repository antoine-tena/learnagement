"""T-116 : moteur absent ou arrêté, compose, mémoire et disque."""

from collections import namedtuple
from pathlib import Path

import pytest

from launcher.doctor.engine import check_compose, check_engine, check_uv
from launcher.doctor.finding import Level
from launcher.doctor.resources import GIB_BYTES, check_disk, check_memory
from launcher.tests.doctor_fakes import FakeMachine

Usage = namedtuple("Usage", "free")


@pytest.fixture
def machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeMachine:
    monkeypatch.delenv("DOCKER_COMMAND", raising=False)
    monkeypatch.delenv("DOCKER_COMPOSE_COMMAND", raising=False)
    return FakeMachine(tmp_path)


@pytest.mark.parametrize(
    ("platform", "command"),
    [
        ("linux", "sudo apt install podman podman-compose"),
        ("darwin", "brew install podman"),
        ("win32", "winget install RedHat.Podman"),
    ],
)
def test_no_engine_gives_the_install_command_of_the_system(
    machine: FakeMachine, platform: str, command: str
) -> None:
    machine.installed, machine.platform = set(), platform
    [finding] = check_engine(machine.context)
    assert finding.level is Level.BLOCKING
    assert "ni podman ni docker" in finding.message
    assert command in finding.fix
    assert check_compose(machine.context) == []


@pytest.mark.parametrize(
    ("platform", "engine", "stderr", "command"),
    [
        ("linux", "docker", "Cannot connect to the Docker daemon", "sudo systemctl start docker"),
        ("linux", "docker", "permission denied on socket", "sudo usermod -aG docker $USER"),
        ("darwin", "podman", "", "podman machine start"),
        ("win32", "podman", "", "podman machine start"),
        ("darwin", "docker", "", "open -a Docker"),
        ("win32", "docker", "", "Docker Desktop.exe"),
    ],
)
def test_stopped_engine_gives_the_restart_command(
    machine: FakeMachine, platform: str, engine: str, stderr: str, command: str
) -> None:
    machine.installed, machine.platform = {engine}, platform
    machine.answer(f"{engine} info", exit_code=1, stderr=stderr)
    [finding] = check_engine(machine.context)
    assert finding.level is Level.BLOCKING
    assert "ne répond pas" in finding.message
    assert command in finding.fix
    assert not machine.context.engine_answers


def test_missing_compose_is_blocking(machine: FakeMachine) -> None:
    machine.answer("podman compose version", exit_code=125)
    [finding] = check_compose(machine.context)
    assert finding.level is Level.BLOCKING
    assert finding.fix == "sudo apt install podman-compose"


def test_uv_missing_without_dependencies_is_blocking(
    machine: FakeMachine, monkeypatch: pytest.MonkeyPatch
) -> None:
    machine.installed = {"podman"}
    monkeypatch.setattr("launcher.doctor.engine._has_launcher_modules", lambda: False)
    [finding] = check_uv(machine.context)
    assert finding.level is Level.BLOCKING
    assert "astral.sh/uv/install.sh" in finding.fix


@pytest.mark.parametrize(("gib", "level"), [(1, Level.BLOCKING), (3, Level.WARNING), (8, Level.OK)])
def test_memory_of_the_engine(machine: FakeMachine, gib: int, level: Level) -> None:
    machine.platform = "darwin"
    machine.answer("podman info --format", stdout=f"{gib * GIB_BYTES}\n")
    [finding] = check_memory(machine.context)
    assert finding.level is level
    if level is not Level.OK:
        assert "podman machine set --memory 6144" in finding.fix


@pytest.mark.parametrize(
    ("gib", "level"), [(2, Level.BLOCKING), (8, Level.WARNING), (50, Level.OK)]
)
def test_free_disk(machine: FakeMachine, gib: int, level: Level) -> None:
    [finding] = check_disk(machine.context, usage=lambda _: Usage(gib * GIB_BYTES))
    assert finding.level is level
