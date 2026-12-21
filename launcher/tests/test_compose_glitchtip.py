"""GlitchTip 7 dans la compose : un seul processus pour le web et les tâches, sans worker."""

import pytest
import yaml

from launcher import compose
from launcher.config import CONTAINERS
from launcher.tests.conftest import compose_variables

GLITCHTIP_SERVICES = ("glitchtip_test", "glitchtip_postgres_test", "glitchtip_valkey_test")


def _services(env_name: str) -> dict[str, dict]:
    protocol = "https" if env_name == "prod" else "http"
    variables = compose_variables(ENV=env_name, INSTANCE_PROTOCOL=protocol)
    return yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))["services"]


def _glitchtip_environment(env_name: str) -> dict[str, str]:
    entries = _services(env_name)["glitchtip_test"]["environment"]
    return dict(entry.split("=", 1) for entry in entries)


@pytest.mark.parametrize("env_name", ["monitoring", "prod"])
def test_glitchtip_services_are_pinned_and_local_only(env_name: str) -> None:
    services = _services(env_name)
    glitchtip_names = {name for name in services if name.startswith("glitchtip")}
    assert glitchtip_names == set(GLITCHTIP_SERVICES)
    assert all("@sha256:" in services[name]["image"] for name in GLITCHTIP_SERVICES)
    assert services["glitchtip_test"]["ports"][0].startswith("127.0.0.1:")


@pytest.mark.parametrize("env_name", ["monitoring", "prod"])
def test_glitchtip_runs_one_process_on_valkey(env_name: str) -> None:
    assert _services(env_name)["glitchtip_test"]["command"] == ["./bin/start.sh"]
    environment = _glitchtip_environment(env_name)
    assert environment["VALKEY_URL"] == "redis://glitchtip_valkey_test:6379/0"
    assert "REDIS_URL" not in environment
    assert environment["SECRET_KEY"] == "${GLITCHTIP_SECRET_KEY}"
    assert "${GLITCHTIP_DB_PASSWORD}" in environment["DATABASE_URL"]


def test_glitchtip_closes_registration_under_the_name_version_7_reads() -> None:
    environment = _glitchtip_environment("prod")
    assert environment["ENABLE_USER_REGISTRATION"] == (
        "${GLITCHTIP_ENABLE_OPEN_USER_REGISTRATION:-false}"
    )
    assert "ENABLE_OPEN_USER_REGISTRATION" not in environment


def test_glitchtip_postgres_has_the_locks_its_partitions_need() -> None:
    command = _services("prod")["glitchtip_postgres_test"]["command"]
    assert command == ["postgres", "-c", "max_locks_per_transaction=512"]
