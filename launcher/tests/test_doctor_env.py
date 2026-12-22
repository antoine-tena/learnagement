"""T-116 : `.env` absent, incomplet, invalide, périmé ; âge des secrets."""

from pathlib import Path

import pytest

from launcher.doctor.envfile import check_env_complete, check_env_present, missing_variables
from launcher.doctor.finding import Level
from launcher.doctor.secrets_age import check_interrupted_rotation, check_secrets_age
from launcher.doctor.stale import check_env_copies, check_env_outdated, outdated_variables
from launcher.env import without_placeholders
from launcher.secrets_state import PENDING_FILE_NAME, now_stamp
from launcher.tests.conftest import Generator
from launcher.tests.doctor_fakes import FakeMachine

SECRET_VALUE = "a-secret-that-must-never-show"


@pytest.fixture
def machine(tmp_path: Path) -> FakeMachine:
    return FakeMachine(tmp_path / "machine")


def test_absent_env_is_a_warning_with_the_first_start_command(machine: FakeMachine) -> None:
    [finding] = check_env_present(machine.context)
    assert finding.level is Level.WARNING
    assert finding.fix.startswith("python3 bootstrap.py")
    assert check_env_complete(machine.context) == []


@pytest.mark.parametrize("env_name", ["dev", "monitoring", "ia", "prod"])
def test_freshly_generated_env_is_complete_and_current(
    generate: Generator, machine: FakeMachine, env_name: str
) -> None:
    variables = without_placeholders(generate(env_name))
    machine.write_env(**variables | {"ENV": env_name})
    assert missing_variables(machine.context) == []
    assert outdated_variables(machine.context) == []
    [finding] = check_env_complete(machine.context)
    assert finding.level is Level.OK


def test_incomplete_env_names_the_missing_variables_and_never_a_value(
    generate: Generator, machine: FakeMachine
) -> None:
    variables = without_placeholders(generate("prod"))
    del variables["MYSQL_ROOT_PASSWORD"]
    variables["JWT_SIGNING_KEY"] = "JWT_SIGNING_KEY"
    variables["MYSQL_USER_PASSWORD"] = SECRET_VALUE
    del variables["BACKUP_PASSWORD"], variables["INTERNAL_PROXY_SECRET"]
    machine.write_env(**variables | {"ENV": "prod"})
    [lost, added] = check_env_complete(machine.context)
    assert lost.level is Level.BLOCKING
    assert lost.message == ".env incomplet : il manque JWT_SIGNING_KEY, MYSQL_ROOT_PASSWORD."
    assert "MYSQL_ROOT_PASSWORD=..." in lost.fix
    assert added.level is Level.WARNING
    assert added.fix == "uv run python Learnagement.py generate-env"
    assert SECRET_VALUE not in str([lost, added])


def test_invalid_value_is_named_without_being_shown(
    generate: Generator, machine: FakeMachine
) -> None:
    variables = without_placeholders(generate("dev"))
    machine.write_env(**variables | {"ENV": "dev", "SESSION_TIMEOUT": "forever-and-ever"})
    [finding] = check_env_complete(machine.context)
    assert finding.level is Level.BLOCKING
    assert "SESSION_TIMEOUT" in finding.message
    assert "forever-and-ever" not in f"{finding.message} {finding.fix}"


def test_outdated_env_gives_the_copy_command_of_the_system(
    generate: Generator, machine: FakeMachine
) -> None:
    variables = without_placeholders(generate("dev"))
    del variables["BACKUP_MAX_AGE_HOURS"], variables["DOCKER_STARTING_TIMEOUT"]
    machine.write_env(**variables | {"ENV": "dev"})
    [finding] = check_env_outdated(machine.context)
    assert finding.level is Level.WARNING
    assert "BACKUP_MAX_AGE_HOURS, DOCKER_STARTING_TIMEOUT" in finding.message
    assert finding.fix == (
        "grep -E '^(BACKUP_MAX_AGE_HOURS|DOCKER_STARTING_TIMEOUT)=' deploy/env.skeleton >> .env"
    )
    machine.platform = "win32"
    assert check_env_outdated(machine.context)[0].fix.startswith("Select-String")


def test_copies_older_than_env_are_reported(machine: FakeMachine) -> None:
    machine.write_env(ENV="dev")
    (machine.root / "deploy" / ".env").write_text("ENV=prod\n", encoding="utf-8")
    [finding] = check_env_copies(machine.context)
    assert finding.fix == "uv run python Learnagement.py generate-env"


@pytest.mark.parametrize(
    ("rotated_at", "level", "text"),
    [
        ("2020-01-01T00:00:00+00:00", Level.WARNING, "conseillé : 365"),
        (now_stamp(), Level.OK, "0 jours"),
        ("", Level.OK, "inconnu"),
    ],
)
def test_age_of_the_secrets(machine: FakeMachine, rotated_at: str, level: Level, text: str) -> None:
    machine.write_env(SECRETS_ROTATED_AT=rotated_at)
    [finding] = check_secrets_age(machine.context)
    assert finding.level is level
    assert text in finding.message


def test_interrupted_rotation_is_blocking(machine: FakeMachine) -> None:
    assert check_interrupted_rotation(machine.context) == []
    (machine.root / PENDING_FILE_NAME).write_text("", encoding="utf-8")
    [finding] = check_interrupted_rotation(machine.context)
    assert finding.level is Level.BLOCKING
    assert "rotate-secrets" in finding.fix
