"""Un Ctrl-C sous `uv run` arrive deux fois : le second ne doit pas couper `compose down`."""

import os
import signal
from pathlib import Path

import pytest

from launcher import docker


@pytest.fixture
def compose_interrupted_while_stopping(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Une compose factice qui envoie un Ctrl-C au lanceur avant d'avoir fini son arrêt."""
    stopped = tmp_path / "stopped"
    compose = tmp_path / "compose"
    compose.write_text(
        f"#!/bin/sh\nkill -INT {os.getpid()}\nsleep 1\ntouch {stopped}\n", encoding="utf-8"
    )
    compose.chmod(0o755)
    monkeypatch.setenv("DOCKER_COMPOSE_COMMAND", str(compose))
    monkeypatch.setattr(docker, "DOCKER_DIR", tmp_path)
    return stopped


def test_second_interrupt_does_not_cut_compose_down(
    compose_interrupted_while_stopping: Path,
) -> None:
    handler = signal.getsignal(signal.SIGINT)

    try:
        docker.compose_down()
    except KeyboardInterrupt:
        pytest.fail("compose down coupé par un second Ctrl-C")

    assert compose_interrupted_while_stopping.exists()
    assert signal.getsignal(signal.SIGINT) is handler
