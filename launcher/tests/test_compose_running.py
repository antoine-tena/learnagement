"""Voir une instance déjà lancée, même quand la compose du moteur n'a pas `ls`."""

from pathlib import Path

import pytest

from launcher import docker

# Comme `podman` avec podman-compose : `ps` répond, `compose ls` n'existe pas
ENGINE_WITHOUT_COMPOSE_LS = """#!/bin/sh
[ "$1" = ps ] || exit 125
case "$*" in *label=com.docker.compose.project=learnagement_dev*) echo 4f2a9c ;; esac
"""


@pytest.fixture
def engine_without_compose_ls(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    engine = tmp_path / "podman"
    engine.write_text(ENGINE_WITHOUT_COMPOSE_LS, encoding="utf-8")
    engine.chmod(0o755)
    monkeypatch.setenv("DOCKER_COMMAND", str(engine))
    monkeypatch.delenv("DOCKER_COMPOSE_COMMAND", raising=False)


@pytest.mark.usefixtures("engine_without_compose_ls")
def test_instance_is_running_when_one_of_its_containers_is() -> None:
    assert docker.is_compose_running("learnagement_dev")


@pytest.mark.usefixtures("engine_without_compose_ls")
def test_instance_is_not_running_without_containers() -> None:
    assert not docker.is_compose_running("learnagement_prod")
