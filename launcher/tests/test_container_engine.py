"""Le moteur de conteneurs : podman ou docker, choisi seul ou forcé dans le .env."""

from collections.abc import Callable

import pytest

from launcher import docker


def _installed(*engines: str) -> Callable[[str], str | None]:
    return lambda name: f"/usr/bin/{name}" if name in engines else None


@pytest.mark.parametrize(
    ("installed", "expected"),
    [(("podman", "docker"), "podman"), (("podman",), "podman"), (("docker",), "docker")],
)
def test_auto_prefers_podman_then_docker(
    monkeypatch: pytest.MonkeyPatch, installed: tuple[str, ...], expected: str
) -> None:
    monkeypatch.setattr(docker.shutil, "which", _installed(*installed))
    monkeypatch.setenv("DOCKER_COMMAND", "auto")
    monkeypatch.setenv("DOCKER_COMPOSE_COMMAND", "auto")
    assert docker.docker_command() == [expected]
    assert docker.compose_command() == [expected, "compose"]


def test_an_old_env_without_the_keys_means_auto(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(docker.shutil, "which", _installed("docker"))
    monkeypatch.delenv("DOCKER_COMMAND", raising=False)
    monkeypatch.delenv("DOCKER_COMPOSE_COMMAND", raising=False)
    assert docker.compose_command() == ["docker", "compose"]


def test_a_forced_engine_is_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(docker.shutil, "which", _installed("podman", "docker"))
    monkeypatch.setenv("DOCKER_COMMAND", "docker")
    monkeypatch.setenv("DOCKER_COMPOSE_COMMAND", "podman-compose")
    assert docker.docker_command() == ["docker"]
    assert docker.compose_command() == ["podman-compose"]


def test_no_engine_says_what_to_install(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(docker.shutil, "which", _installed())
    monkeypatch.setenv("DOCKER_COMMAND", "auto")
    with pytest.raises(docker.NoContainerEngineError):
        docker.docker_command()
