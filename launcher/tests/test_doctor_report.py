"""T-116 : conteneurs en échec, secrets masqués, code de sortie, sans dépendance ni moteur."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from launcher.doctor.containers import check_containers, failure_of, parse_containers
from launcher.doctor.report import CHECKS, diagnose, render, run_doctor
from launcher.masking import mask
from launcher.tests.conftest import ROOT
from launcher.tests.doctor_fakes import FakeMachine

ROOT_PASSWORD = "root-pass-1234567"
JWT_KEY = "k" * 40
LOG = (
    f"Access denied, password {ROOT_PASSWORD}\n"
    f"token Bearer eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl key {JWT_KEY}\n"
    "mysql://learnagement:hunter2hunter2@db:3306 refused for jeanne.dupont@example.org\n"
    "client 203.0.113.9 password='s3cr3t-inline' GLITCHTIP=" + "a1" * 20 + "\n"
)
SHOWN_NOWHERE = (
    ROOT_PASSWORD,
    JWT_KEY,
    "eyJhbGciOi",
    "hunter2hunter2",
    "jeanne.dupont",
    "203.0.113.9",
    "s3cr3t-inline",
    "a1" * 20,
)


@pytest.fixture
def machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeMachine:
    monkeypatch.delenv("DOCKER_COMMAND", raising=False)
    fake = FakeMachine(tmp_path)
    fake.write_env(
        ENV="dev",
        INSTANCE_NAME="dev",
        MYSQL_ROOT_PASSWORD=ROOT_PASSWORD,
        JWT_SIGNING_KEY=JWT_KEY,
    )
    return fake


@pytest.mark.parametrize(
    ("state", "status", "expected"),
    [
        ("exited", "Exited (1) 2 minutes ago", "code 1"),
        ("exited", "Exited (0) 2 minutes ago", ""),
        ("exited", "Exited (143) 2 minutes ago", ""),
        ("running", "Up 2 minutes (unhealthy)", "sonde"),
        ("running", "Up 2 minutes (healthy)", ""),
        ("restarting", "Restarting (1) 3 seconds ago", "boucle"),
        ("created", "Created", "jamais démarré"),
    ],
)
def test_which_containers_failed(state: str, status: str, expected: str) -> None:
    [container] = parse_containers(f"learnagement_web_dev|{state}|{status}")
    reason = failure_of(container)
    assert (expected in reason) if expected else reason == ""


def test_failed_container_shows_its_log_without_any_secret(machine: FakeMachine) -> None:
    machine.answer(
        "podman ps -a",
        stdout="learnagement_data_mysql_dev|exited|Exited (1) now\nautre_dev|exited|Exited (1)\n",
    )
    machine.answer("podman logs", stdout=LOG)
    [finding] = check_containers(machine.context)
    assert "learnagement_data_mysql_dev" in finding.message
    assert finding.fix.startswith("podman logs learnagement_data_mysql_dev")
    assert any("Access denied" in line for line in finding.details)
    shown = render([finding])
    assert not [secret for secret in SHOWN_NOWHERE if secret in shown]


def test_whole_report_shows_no_secret(machine: FakeMachine) -> None:
    machine.answer("podman ps -a", stdout="learnagement_web_dev|exited|Exited (2) now\n")
    machine.answer("podman logs", stderr=LOG)
    shown = render(diagnose(machine.context))
    assert not [secret for secret in SHOWN_NOWHERE if secret in shown]
    assert "problème(s) bloquant(s)" in shown


def test_exit_code_follows_blocking_problems(
    machine: FakeMachine, capsys: pytest.CaptureFixture[str]
) -> None:
    machine.answer("podman info", exit_code=1)
    assert run_doctor(machine.context) == 1
    assert "[bloquant] Le moteur" in capsys.readouterr().out


def test_a_crashing_check_does_not_stop_the_others(
    machine: FakeMachine, monkeypatch: pytest.MonkeyPatch
) -> None:
    def check_broken(_: object) -> list:
        raise ValueError(ROOT_PASSWORD)

    monkeypatch.setattr("launcher.doctor.report.CHECKS", (check_broken, *CHECKS[:1]))
    [broken, uv] = diagnose(machine.context)
    assert broken.message == "Le contrôle check_broken n'a pas pu se faire (ValueError)."
    assert uv.message == "uv est installé."


def test_masking_keeps_ordinary_text() -> None:
    line = "learnagement_web_dev exited with code 1 on 127.0.0.1:40080, ENV=dev"
    assert mask(line) == line


@pytest.mark.skipif(os.name == "nt", reason="PATH vide : propre à Linux et macOS")
def test_doctor_runs_without_dependencies_nor_engine() -> None:
    """Sans les paquets du lanceur (`-S`) ni rien dans le PATH."""
    result = subprocess.run(
        [sys.executable, "-E", "-S", "Learnagement.py", "doctor"],
        cwd=ROOT,
        env={"PATH": "/nonexistent"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, result.stderr
    assert "ni podman ni docker" in result.stdout
    assert "Traceback" not in result.stderr
