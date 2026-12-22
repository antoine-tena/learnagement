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


def test_glitchtip_is_reachable_by_a_host_name_django_accepts() -> None:
    """Django refuse les soulignés d'un nom d'hôte : le battement de la sauvegarde passe par là."""
    networks = _services("prod")["glitchtip_test"]["networks"]
    assert networks["learnagement_back_test"] == {"aliases": ["glitchtip"]}
    assert "learnagement_front_test" in networks


def test_glitchtip_may_probe_an_instance_whose_name_resolves_privately() -> None:
    environment = _glitchtip_environment("prod")
    assert environment["GLITCHTIP_UPTIME_ALLOW_PRIVATE_IPS"] == "true"
    assert "GLITCHTIP_ALLOW_PRIVATE_IPS" not in environment


def _production_in_mode(mode: str, **variables: str) -> dict:
    rendered = compose.render_compose(
        CONTAINERS["prod"],
        compose_variables(ENV="prod", INSTANCE_PROTOCOL="https", TRAEFIK_MODE=mode, **variables),
    )
    return yaml.safe_load(rendered)["services"]["glitchtip_test"]


def test_domain_mode_serves_glitchtip_under_its_path() -> None:
    glitchtip = _production_in_mode("domain", DOMAIN="example.org", ACME_EMAIL="a@example.org")
    assert "BASE_PATH=/suivi" in glitchtip["environment"]
    assert any(label.endswith("certresolver=myresolver") for label in glitchtip["labels"])


def test_domain_mode_with_local_certificates_asks_no_acme_resolver() -> None:
    glitchtip = _production_in_mode(
        "domain", DOMAIN="example.org", ACME_EMAIL="a@example.org", TRAEFIK_LOCAL_TLS="true"
    )
    assert not any("certresolver" in label for label in glitchtip["labels"])


def test_local_mode_serves_glitchtip_at_the_root_of_its_port() -> None:
    glitchtip = _production_in_mode("local")
    assert not any(entry.startswith("BASE_PATH") for entry in glitchtip["environment"])
    assert "labels" not in glitchtip
