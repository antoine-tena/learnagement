"""La compose assemblée par fragments et les parts de l'environnement, sans docker."""

from pathlib import Path

import pytest
import yaml

from launcher import compose, env
from launcher.config import (
    COMPOSE_DIR,
    COMPOSE_FRAGMENTS,
    CONTAINER_APP_DIRS,
    CONTAINERS,
    ENV_FREE_APP_DIRS,
)
from launcher.tests.conftest import compose_variables

VARIABLES = compose_variables()
PROD_VARIABLES = compose_variables(ENV="prod", INSTANCE_PROTOCOL="https")


@pytest.mark.parametrize("env_name", sorted(CONTAINERS))
def test_each_environment_gets_a_valid_compose(env_name: str) -> None:
    variables = PROD_VARIABLES if env_name == "prod" else VARIABLES
    services = yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))["services"]
    assert len(services) == len(CONTAINERS[env_name])
    assert ("front_nextjs_test" in services) is (env_name != "prod")


def test_every_fragment_is_valid_and_known() -> None:
    every_container = sorted(CONTAINER_APP_DIRS)
    rendered = compose.render_compose(every_container, PROD_VARIABLES)
    assert len(yaml.safe_load(rendered)["services"]) == len(every_container)


def test_every_container_has_a_fragment() -> None:
    assert sorted(COMPOSE_FRAGMENTS) == sorted(CONTAINER_APP_DIRS)
    assert all(Path(fragment).is_file() for fragment in COMPOSE_FRAGMENTS.values())


def test_passwords_stay_out_of_the_compose_file() -> None:
    rendered = compose.render_compose(CONTAINERS["prod"], PROD_VARIABLES)
    assert "${MYSQL_USER_PASSWORD}" in rendered


def test_podman_maps_the_user_into_the_frontend() -> None:
    """Sous podman sans root, `node` est l'utilisateur de la machine : il écrit node_modules."""
    variables = VARIABLES | {"USERNS_MODE": compose.userns_mode("/usr/bin/podman")}
    services = yaml.safe_load(compose.render_compose(CONTAINERS["dev"], variables))["services"]
    assert services["front_nextjs_test"]["userns_mode"] == "keep-id"
    assert services["front_php_test"]["userns_mode"] == "keep-id:uid=33,gid=33"
    assert compose.userns_mode("docker") == "host"
    docker_services = yaml.safe_load(compose.render_compose(CONTAINERS["dev"], VARIABLES))[
        "services"
    ]
    assert "userns_mode" not in docker_services["front_php_test"]


def test_launcher_waits_as_long_as_the_health_checks() -> None:
    services = yaml.safe_load(compose.render_compose(CONTAINERS["dev"], VARIABLES))["services"]
    for service in services.values():
        check = service.get("healthcheck", {})
        budget = int(check.get("retries", 0)) * int(str(check.get("interval", "0s")).rstrip("s"))
        assert budget <= compose.READY_TIMEOUT_SECONDS


def test_podman_ps_reads_health_from_status() -> None:
    """podman rend un tableau sur plusieurs lignes, sans clé Health."""
    output = (
        '[\n {"State": "running", "Status": "Up 3 minutes (healthy)"},\n'
        ' {"State": "running", "Status": "Up 9 seconds (starting)"},\n'
        ' {"State": "running", "Status": "Up 2 hours"}\n]\n'
    )
    readiness = [compose._is_ready(container) for container in compose.parse_compose_ps(output)]
    assert readiness == [True, False, True]


def test_podman_compose_ps_has_no_all_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMPOSE_COMMAND", "podman compose")
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "learnagement_test")
    assert "--all" not in compose.compose_ps_command(is_podman=True)
    assert "--all" in compose.compose_ps_command(is_podman=False)


def test_compose_ps_accepts_a_list_or_one_object_per_line() -> None:
    as_list = '[{"State": "running"}, {"State": "exited", "ExitCode": 0}]'
    per_line = '{"State": "running"}\n{"State": "exited", "ExitCode": 0}\n'
    assert compose.parse_compose_ps(as_list) == compose.parse_compose_ps(per_line)


def test_env_parts_are_merged(tmp_path: Path) -> None:
    (tmp_path / ".env.default").write_text("INSTANCE_NAME=test\n", encoding="utf-8")
    (tmp_path / ".env.git").write_text("GIT_COMMIT=abc123\n", encoding="utf-8")
    (tmp_path / ".env_dev.env").write_text("ENV=dev\n", encoding="utf-8")
    assert env.load_env_parts(tmp_path) == {"INSTANCE_NAME": "test", "GIT_COMMIT": "abc123"}


def test_a_key_defined_in_two_parts_is_refused(tmp_path: Path) -> None:
    (tmp_path / ".env.default").write_text("GIT_COMMIT=a\n", encoding="utf-8")
    (tmp_path / ".env.git").write_text("GIT_COMMIT=b\n", encoding="utf-8")
    with pytest.raises(ValueError, match="GIT_COMMIT"):
        env.load_env_parts(tmp_path)


def test_next_backup_is_today_or_tomorrow() -> None:
    from datetime import datetime, time

    from launcher.backups.schedule import PARIS, parse_backup_at, seconds_until

    morning = datetime(2026, 11, 17, 8, 0, tzinfo=PARIS)
    assert parse_backup_at("22h30") == time(22, 30)
    assert seconds_until(time(9, 0), morning) == 3600
    assert seconds_until(time(7, 0), morning) == 23 * 3600


def test_production_is_backed_up_with_a_health_check() -> None:
    services = yaml.safe_load(compose.render_compose(CONTAINERS["prod"], PROD_VARIABLES))[
        "services"
    ]
    backup = services["data_mysql_backup_test"]
    assert backup["healthcheck"]["test"][-1] == "health"
    assert "${MYSQL_USER_PASSWORD}" in str(backup["environment"])


def test_production_has_phpmyadmin_on_the_machine_only() -> None:
    """La base de prod contient des données personnelles : aucun accès depuis le réseau."""
    services = yaml.safe_load(compose.render_compose(CONTAINERS["prod"], PROD_VARIABLES))[
        "services"
    ]
    assert services["phpmyadmin_test"]["ports"][0].startswith("127.0.0.1:")


@pytest.mark.parametrize("env_name", ["monitoring", "prod"])
def test_monitoring_and_prod_include_glitchtip_with_pinned_digests(env_name: str) -> None:
    variables = PROD_VARIABLES if env_name == "prod" else VARIABLES
    rendered = compose.render_compose(CONTAINERS[env_name], variables)
    services = yaml.safe_load(rendered)["services"]
    for prefix in ("glitchtip", "glitchtip_worker", "glitchtip_postgres", "glitchtip_valkey"):
        service = services[f"{prefix}_test"]
        assert "@sha256:" in service["image"]
    assert services["glitchtip_test"]["ports"][0].startswith("127.0.0.1:")
    assert "${GLITCHTIP_SECRET_KEY}" in rendered
    assert "${GLITCHTIP_DB_PASSWORD}" in rendered


def test_env_never_lands_under_the_web_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le .env de l'instance (mots de passe, clé JWT) n'est jamais servi par Apache."""
    monkeypatch.chdir(tmp_path)
    compose_dir, web_dir = Path(COMPOSE_DIR), Path(ENV_FREE_APP_DIRS[0])
    for directory in (compose_dir, web_dir):
        directory.mkdir(parents=True)
    (tmp_path / ".env").write_text(
        "ENV=prod\n"
        "JWT_SIGNING_KEY=test-jwt-key\n"
        "INTERNAL_PROXY_SECRET=test-proxy-secret\n"
        "MYSQL_ROOT_PASSWORD=test-root-pw\n"
        "MYSQL_USER_PASSWORD=test-user-pw\n"
        "BACKUP_PASSWORD=test-backup-pw\n"
        "GLITCHTIP_DB_PASSWORD=test-gt-db-pw\n"
        "GLITCHTIP_SECRET_KEY=test-gt-secret\n"
        "KEYCLOAK_ADMIN_PASSWORD=test-kc-pw\n",
        encoding="utf-8",
    )
    (web_dir / ".env").write_text("STALE=1\n", encoding="utf-8")
    monkeypatch.setattr(env, "_env_dirs", lambda: [compose_dir])
    env.propagate_env()
    assert (compose_dir / ".env").is_file()
    assert (compose_dir / ".env.web").is_file()
    assert "MYSQL_ROOT_PASSWORD" not in env.load_env_file(compose_dir / ".env.web")
    assert not (web_dir / ".env").exists()
    assert not set(ENV_FREE_APP_DIRS) & set(CONTAINER_APP_DIRS.values())


@pytest.mark.parametrize("env_name", sorted(CONTAINERS))
def test_every_service_has_resource_limits_and_healthcheck(env_name: str) -> None:
    """Chaque conteneur borne mémoire et CPU et expose une sonde de santé."""
    variables = PROD_VARIABLES if env_name == "prod" else VARIABLES
    services = yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))["services"]
    for name, service in services.items():
        limits = service.get("deploy", {}).get("resources", {}).get("limits", {})
        assert limits.get("memory"), f"{name} sans limite mémoire"
        assert limits.get("cpus"), f"{name} sans limite CPU"
        assert service.get("healthcheck", {}).get("test"), f"{name} sans sonde de santé"


@pytest.mark.parametrize("env_name", sorted(CONTAINERS))
def test_every_dependency_is_a_service_of_the_environment(env_name: str) -> None:
    """Un `depends_on` vers un service absent empêche l'environnement de démarrer."""
    variables = PROD_VARIABLES if env_name == "prod" else VARIABLES
    services = yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))["services"]
    for name, service in services.items():
        missing = set(service.get("depends_on", {})) - set(services)
        assert not missing, f"{name} attend {missing}"
