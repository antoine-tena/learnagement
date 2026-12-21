"""`start` n'arrête que l'instance qu'il a lancée, jamais une instance déjà en route."""
import os
import sys

import pytest
from click.testing import CliRunner

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import Learnagement as launcher  # noqa: E402

ENV = {"ENV": "dev", "COMPOSE_PROJECT_NAME": "essai", "DOCKER_COMPOSE_COMMAND": "docker compose"}


@pytest.fixture
def calls(monkeypatch, tmp_path):
    """Remplace Docker par un journal des appels ; `calls.running` dit si l'instance tourne."""
    class Calls(list):
        running = False
        error = None

    journal = Calls()

    async def fake_start(*_args, **_kwargs):
        journal.append("start")
        if journal.error:
            raise journal.error

    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("")
    monkeypatch.setenv("ENV", "dev")
    monkeypatch.setattr(launcher, "previous_env", lambda: ENV)
    monkeypatch.setattr(launcher, "__is_compose_running", lambda *_args: journal.running)
    monkeypatch.setattr(launcher, "__start__", fake_start)
    monkeypatch.setattr(launcher, "__stop__", lambda: journal.append("stop"))
    return journal


def _start(*options):
    return CliRunner().invoke(launcher.cli, ["start", *options])


def test_second_start_leaves_the_running_instance_alone(calls):
    calls.running = True
    _start()
    assert calls == []


def test_test_option_stops_nothing(calls):
    _start("--test")
    assert calls == []


def test_instance_is_stopped_when_start_ends(calls):
    _start()
    assert calls == ["start", "stop"]


@pytest.mark.parametrize("error", [RuntimeError("panne"), KeyboardInterrupt()])
def test_instance_is_stopped_after_an_error_or_ctrl_c(calls, error):
    calls.error = error
    _start()
    assert calls == ["start", "stop"]


def test_restart_stops_then_starts(calls):
    _start("--restart")
    assert calls == ["stop", "start", "stop"]
