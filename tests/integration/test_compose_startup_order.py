"""Check the assembled Compose services, health dependencies, ports, and mounts."""

import sys
from pathlib import Path

import pytest
import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT))
try:
    from launcher import compose
    from launcher.config import CONTAINERS
finally:
    sys.path.remove(str(REPOSITORY_ROOT))

INSTANCE = "ci-order"
MIGRATIONS_MOUNT = "../database/migrations:/flyway/sql:ro"
PHPMYADMIN_CONFIG = "deploy/phpmyadmin/config.user.inc.php"


def render(containers: list[str]) -> dict:
    variables = {name: "x" for name in compose.COMPOSE_VARIABLES}
    variables |= {"INSTANCE_NAME": INSTANCE, "USERNS_MODE": "host"}
    return yaml.safe_load(compose.render_compose(containers, variables))


@pytest.fixture(autouse=True)
def from_repository_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """The launcher reads its fragments through paths relative to the repository root."""
    monkeypatch.chdir(REPOSITORY_ROOT)


def test_assembled_compose_waits_for_mysql_and_backend_health() -> None:
    document = render(CONTAINERS["dev"])
    services = document["services"]
    mysql = f"data_mysql_{INSTANCE}"
    flyway = f"flyway_{INSTANCE}"
    backend = f"backend_python_{INSTANCE}"

    assert services[mysql]["container_name"] == f"learnagement_data_mysql_{INSTANCE}"
    assert "ports" not in services[mysql]
    assert f"learnagement_back_{INSTANCE}" in services[mysql]["networks"]
    assert f"learnagement_persistent_db_{INSTANCE}" in document["volumes"]
    assert services[flyway]["depends_on"][mysql]["condition"] == "service_healthy"
    assert services[backend]["depends_on"][mysql]["condition"] == "service_healthy"
    assert services[backend]["depends_on"][flyway]["condition"] == "service_completed_successfully"
    assert (REPOSITORY_ROOT / PHPMYADMIN_CONFIG).is_file()
    phpmyadmin_volumes = services[f"phpmyadmin_{INSTANCE}"]["volumes"]
    assert phpmyadmin_volumes == [
        "./phpmyadmin/config.user.inc.php:/etc/phpmyadmin/config.user.inc.php:ro"
    ]
    frontends = [name for name in services if name.startswith("front_")]
    assert len(frontends) == 3
    for frontend in frontends:
        assert services[frontend]["depends_on"][backend]["condition"] == "service_healthy"


def test_only_flyway_mounts_the_migrations_read_only() -> None:
    services = render(CONTAINERS["dev"])["services"]

    assert services[f"flyway_{INSTANCE}"]["volumes"] == [MIGRATIONS_MOUNT]
    assert not [v for v in services[f"data_mysql_{INSTANCE}"]["volumes"] if "database/" in v]


def test_a_partial_selection_renders_only_its_services() -> None:
    mysql = f"data_mysql_{INSTANCE}"
    backend = f"backend_python_{INSTANCE}"

    assert set(render(["data_mysql"])["services"]) == {mysql}
    assert set(render(["data_mysql", "backend"])["services"]) == {mysql, backend}


def test_nextjs_dev_container_configuration() -> None:
    nextjs = render(CONTAINERS["dev"])["services"][f"front_nextjs_{INSTANCE}"]
    nextjs_dir = REPOSITORY_ROOT / "lab" / "javascript" / "nextjs"

    assert nextjs["build"]["context"] == "../lab/javascript/nextjs"
    assert nextjs["build"]["dockerfile"] == "Containerfile"
    assert "/health" in " ".join(nextjs["healthcheck"]["test"])
    assert (nextjs_dir / "Containerfile").is_file()
    entrypoint = (nextjs_dir / "container" / "entrypoint.sh").read_text(encoding="utf-8")
    assert "set -e" in entrypoint
    assert "exec pnpm dev" in entrypoint
