"""Deux processus de l'API comptent ensemble les échecs et le débit (learnagement#T-101)."""

import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from auth import login_throttle
from auth.rate_limit import ACTIVATION_RATE_LIMIT
from tests import api_process, throttle_database

API_DIR = Path(__file__).resolve().parents[1]
UNAUTHORIZED = 401
TOO_MANY_REQUESTS = 429


@pytest.fixture
def processes(tmp_path: Path) -> Iterator[list[subprocess.Popen[str]]]:
    database_url = f"sqlite:///{tmp_path / 'throttle.db'}"
    throttle_database.create_database(database_url).dispose()
    environment = os.environ | {throttle_database.URL_VARIABLE: database_url}
    command = [sys.executable, "-m", api_process.__name__]
    started = [
        subprocess.Popen(
            command,
            cwd=API_DIR,
            env=environment,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        for _ in range(2)
    ]
    yield started
    for process in started:
        process.kill()
        process.wait()


def ask(process: subprocess.Popen[str], request_name: str) -> int:
    assert process.stdin is not None
    assert process.stdout is not None
    process.stdin.write(f"{request_name}\n")
    process.stdin.flush()
    for line in process.stdout:
        if line.startswith(api_process.STATUS_PREFIX):
            return int(line.removeprefix(api_process.STATUS_PREFIX))
    raise AssertionError("Le processus de l'API s'est arrêté")


def test_the_sixth_failure_is_refused_by_either_process(
    processes: list[subprocess.Popen[str]],
) -> None:
    first, second = processes
    free_attempts = login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP
    statuses = [ask(processes[attempt % 2], "login") for attempt in range(free_attempts)]
    assert statuses == [UNAUTHORIZED] * free_attempts
    assert ask(second, "login") == TOO_MANY_REQUESTS
    assert ask(first, "login") == TOO_MANY_REQUESTS


def test_the_route_rate_limit_is_counted_across_processes(
    processes: list[subprocess.Popen[str]],
) -> None:
    threshold = int(ACTIVATION_RATE_LIMIT.split("/")[0])
    statuses = [ask(processes[attempt % 2], "activation") for attempt in range(threshold)]
    assert TOO_MANY_REQUESTS not in statuses
    assert ask(processes[0], "activation") == TOO_MANY_REQUESTS
    assert ask(processes[1], "activation") == TOO_MANY_REQUESTS
