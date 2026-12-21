"""La compose avec et sans Traefik : ce que chaque mode publie, route et monte."""

import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from launcher import compose, docker, traefik
from launcher.config import CONTAINERS
from launcher.tests.conftest import compose_variables

PROD = {"ENV": "prod", "INSTANCE_PROTOCOL": "https", "FRONT_PHP_PROTOCOL": "https"}
DOCKER_SOCKET = "docker.sock"


def render(containers: list[str], **overrides: str) -> dict[str, Any]:
    rendered = compose.render_compose(containers, compose_variables(**overrides))
    return yaml.safe_load(rendered)


def prod(mode: str = "local", extra: tuple[str, ...] = (), **overrides: str) -> dict[str, Any]:
    return render([*CONTAINERS["prod"], *extra], **PROD, TRAEFIK_MODE=mode, **overrides)


def labels_of(parsed: dict[str, Any], service: str) -> list[str]:
    return parsed["services"][service]["labels"]


def test_development_has_no_traefik_and_publishes_its_ports() -> None:
    parsed = render(CONTAINERS["dev"])
    services = parsed["services"]
    assert not {name for name in services if "traefik" in name or "socket_proxy" in name}
    assert services["front_php_test"]["ports"] == ["40080:x"]
    assert "labels" not in services["front_php_test"]
    assert services["front_php_test"]["environment"][-1] == "TRUSTED_PROXY_IPS="
    assert "ipam" not in parsed["networks"]["learnagement_front_test"]
    assert "learnagement_socket_proxy_test" not in parsed["networks"]


def test_development_mounts_its_code_and_builds_the_dev_target() -> None:
    services = render(CONTAINERS["dev"])["services"]
    for name, code in (
        ("front_php_test", "../app/web:/var/www/html"),
        ("backend_python_test", "../app/api/:/app/"),
        ("front_dashplotly_test", "../app/dashboards/:/app/"),
    ):
        assert code in services[name]["volumes"]
        assert services[name]["build"]["target"] == "dev"


def test_published_ports_of_the_backend_and_phpmyadmin_stay_on_the_machine() -> None:
    services = render(CONTAINERS["dev"])["services"]
    assert services["backend_python_test"]["ports"][0].startswith("127.0.0.1:")
    assert services["phpmyadmin_test"]["ports"][0].startswith("127.0.0.1:")


def test_production_in_local_mode_goes_through_traefik() -> None:
    parsed = prod("local")
    services = parsed["services"]
    assert "ports" not in services["front_php_test"]
    assert "ports" not in services["front_dashplotly_test"]
    assert services["front_php_test"]["environment"][-1] == "TRUSTED_PROXY_IPS=172.28.0.2"
    rules = [label for label in labels_of(parsed, "front_php_test") if ".rule=" in label]
    assert any("Host(`www.learn.example.org`)" in rule for rule in rules)
    assert any(rule.endswith("PathPrefix(`/`)") for rule in rules)
    assert not any("certresolver" in label for label in labels_of(parsed, "front_php_test"))
    front = parsed["networks"]["learnagement_front_test"]
    assert front["ipam"]["config"] == [{"subnet": "172.28.0.0/24", "ip_range": "172.28.0.128/25"}]


def test_traefik_publishes_the_port_of_each_front_in_local_mode() -> None:
    traefik_service = prod("local")["services"]["reverse_proxy_traefik_test"]
    assert "40080:40080" in traefik_service["ports"]
    assert "48050:48050" in traefik_service["ports"]
    assert "--entrypoints.ep_front_php.address=:40080" in traefik_service["command"]
    assert "--entrypoints.ep_front_dashplotly.address=:48050" in traefik_service["command"]
    assert "127.0.0.1:8080:8080" in traefik_service["ports"]
    assert "48080:48080" not in traefik_service["ports"]
    assert traefik_service["networks"]["learnagement_front_test"] == {"ipv4_address": "172.28.0.2"}
    assert "./certs/traefik:/certs:ro" in traefik_service["volumes"]


def test_production_in_domain_mode_asks_lets_encrypt() -> None:
    parsed = prod("domain", ACME_STAGING="false")
    command = parsed["services"]["reverse_proxy_traefik_test"]["command"]
    assert "--certificatesresolvers.myresolver.acme.email=ops@learn.example.org" in command
    assert not [line for line in command if "acme-staging" in line]
    assert not [line for line in command if "ep_front_php" in line]
    assert "traefik.http.routers.front_php_test.tls.certresolver=myresolver" in labels_of(
        parsed, "front_php_test"
    )
    assert "learnagement_persistent_letsencrypt_test" in parsed["volumes"]
    assert not any("_port." in label for label in labels_of(parsed, "front_php_test"))


def test_lets_encrypt_staging_is_asked_only_when_set() -> None:
    staging = prod("domain", ACME_STAGING="true")["services"]["reverse_proxy_traefik_test"]
    assert any("acme-staging" in line for line in staging["command"])


def test_local_mode_has_no_letsencrypt_volume() -> None:
    assert "learnagement_persistent_letsencrypt_test" not in prod("local")["volumes"]


def test_production_without_traefik_publishes_the_fronts_again() -> None:
    services = prod("none")["services"]
    assert "reverse_proxy_traefik_test" not in services
    assert "socket_proxy_test" not in services
    assert services["front_php_test"]["ports"] == ["40080:x"]
    assert services["front_php_test"]["environment"][-1] == "TRUSTED_PROXY_IPS="


def test_production_builds_the_prod_target_and_mounts_no_code() -> None:
    """Le code est dans l'image : rien n'est monté sur son dossier."""
    services = prod("local")["services"]
    code_dirs = {"/var/www/html", "/app", "/app/"}
    for name in ("front_php_test", "backend_python_test", "front_dashplotly_test"):
        assert services[name]["build"]["target"] == "prod"
        destinations = {volume.split(":")[1] for volume in services[name]["volumes"]}
        assert not destinations & code_dirs


def test_the_web_gets_the_proxy_secret_and_the_trusted_proxy() -> None:
    web = prod("local")["services"]["front_php_test"]
    assert "INTERNAL_PROXY_SECRET=${INTERNAL_PROXY_SECRET}" in web["environment"]
    assert web["env_file"] == [".env.web"]
    api = prod("local")["services"]["backend_python_test"]
    assert "INTERNAL_PROXY_SECRET=${INTERNAL_PROXY_SECRET}" in api["environment"]


def test_dashboards_get_the_public_urls_and_keep_the_older_variables() -> None:
    for parsed in (render(CONTAINERS["dev"]), prod("local"), prod("domain")):
        dash = parsed["services"]["front_dashplotly_test"]
        assert "INSTANCE_URL=${INSTANCE_URL}" in dash["environment"]
        assert "FRONT_PHP_URL=${FRONT_PHP_URL}" in dash["environment"]
        assert "FRONT_DASH_URL=${FRONT_DASH_URL}" in dash["environment"]
        assert dash["env_file"] == [".env.dashboards"]  # INSTANCE_PROTOCOL et FRONT_PHP_PORT y sont


def test_production_keeps_the_daily_backup() -> None:
    assert "data_mysql_backup_test" in prod("local")["services"]


@pytest.mark.parametrize("mode", ["none", "local", "domain"])
def test_phpmyadmin_in_production_answers_on_the_machine_only(mode: str) -> None:
    """La base porte des données personnelles : phpMyAdmin s'ouvre sur place ou par SSH."""
    services = prod(mode)["services"]
    phpmyadmin = services["phpmyadmin_test"]
    assert phpmyadmin["ports"] == ["127.0.0.1:48080:x"]
    assert "labels" not in phpmyadmin
    assert "learnagement_front_test" not in phpmyadmin["networks"]
    if mode != "none":
        published = services["reverse_proxy_traefik_test"]["ports"]
        assert not [port for port in published if "48080" in port]


def test_dashboards_are_a_path_of_the_web_in_domain_mode() -> None:
    """Même hôte que le web : le cookie de session les suit."""
    labels = labels_of(prod("domain"), "front_dashplotly_test")
    rules = [label.split(".rule=")[1] for label in labels if ".rule=" in label]
    assert rules == [
        "(Host(`www.learn.example.org`) || Host(`www.test.invalid`)) && PathPrefix(`/dash/`)"
    ]


def test_dashboards_keep_their_port_in_local_mode() -> None:
    labels = labels_of(prod("local"), "front_dashplotly_test")
    assert not [label for label in labels if "/dash/" in label]
    assert "traefik.http.routers.front_dashplotly_test_port.rule=PathPrefix(`/`)" in labels


@pytest.mark.parametrize("domain", ["", "localhost", "app.localhost"])
def test_domain_mode_refuses_a_local_domain(domain: str) -> None:
    with pytest.raises(ValueError, match="DOMAIN"):
        prod("domain", DOMAIN=domain)


def test_domain_mode_needs_a_mail_for_lets_encrypt() -> None:
    with pytest.raises(ValueError, match="ACME_EMAIL"):
        prod("domain", ACME_EMAIL="")


def test_an_unknown_mode_is_refused() -> None:
    with pytest.raises(ValueError, match="TRAEFIK_MODE"):
        prod("nope")


def test_traefik_must_sit_in_the_lower_half_of_the_front_network() -> None:
    with pytest.raises(ValueError, match="moitié basse"):
        prod("local", TRAEFIK_FRONT_IP="172.28.0.200")


def test_only_the_socket_proxy_sees_the_engine_socket() -> None:
    services = prod("local")["services"]
    sockets = {
        name
        for name, service in services.items()
        if any("podman.sock" in volume for volume in service.get("volumes", []))
    }
    assert sockets == {"socket_proxy_test"}
    proxy = services["socket_proxy_test"]
    assert "POST=0" in proxy["environment"]
    assert proxy["volumes"] == ["/run/test/podman.sock:/var/run/docker.sock:ro"]
    assert proxy["read_only"] is True


@pytest.mark.parametrize(("userns", "has_label"), [("keep-id", True), ("host", False)])
def test_selinux_label_is_dropped_under_podman_only(userns: str, has_label: bool) -> None:
    proxy = prod("local", USERNS_MODE=userns)["services"]["socket_proxy_test"]
    assert ("label=disable" in proxy["security_opt"]) is has_label


def test_the_proxy_network_is_closed_to_the_outside() -> None:
    parsed = prod("local")
    assert parsed["networks"]["learnagement_socket_proxy_test"]["internal"] is True
    assert list(parsed["services"]["socket_proxy_test"]["networks"]) == [
        "learnagement_socket_proxy_test"
    ]


def test_every_traefik_dynamic_file_the_compose_mounts_exists() -> None:
    from pathlib import Path

    volumes = prod("local")["services"]["reverse_proxy_traefik_test"]["volumes"]
    for volume in volumes:
        source = volume.split(":")[0]
        if source.startswith("./traefik/"):
            assert (Path("deploy") / source).is_file()


class FakeRun:
    """`podman info` ou `docker` simulé : la sortie, sans lancer de moteur."""

    def __init__(self, stdout: str) -> None:
        self.stdout = stdout

    def __call__(self, *args: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 0, stdout=self.stdout)


def test_the_podman_socket_comes_from_podman_info(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "/usr/bin/podman")
    monkeypatch.setattr(
        docker.subprocess, "run", FakeRun("/run/user/4242/podman/podman.sock true\n")
    )
    assert docker.engine_socket_path() == "/run/user/4242/podman/podman.sock"


def test_a_stopped_podman_socket_says_how_to_start_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "/usr/bin/podman")
    monkeypatch.setattr(
        docker.subprocess, "run", FakeRun("/run/user/4242/podman/podman.sock false")
    )
    with pytest.raises(docker.ContainerSocketError, match="systemctl --user enable --now"):
        docker.engine_socket_path()


def test_a_directory_at_podman_socket_path_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_sock = tmp_path / "podman.sock"
    fake_sock.mkdir()
    monkeypatch.setenv("DOCKER_COMMAND", "/usr/bin/podman")
    monkeypatch.setattr(docker.subprocess, "run", FakeRun(f"{fake_sock} true\n"))
    with pytest.raises(docker.ContainerSocketError, match="n'est pas un socket Unix"):
        docker.engine_socket_path()


def test_the_docker_socket_is_the_default_or_docker_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_COMMAND", "docker")
    monkeypatch.delenv("DOCKER_HOST", raising=False)
    assert docker.engine_socket_path() == "/var/run/docker.sock"
    monkeypatch.setenv("DOCKER_HOST", "unix:///home/dev/docker.sock")
    assert docker.engine_socket_path() == "/home/dev/docker.sock"


def test_traefik_mode_defaults_follow_the_environment() -> None:
    assert traefik.default_mode("dev") == traefik.MODE_NONE
    assert traefik.default_mode("prod") == traefik.MODE_LOCAL


def test_the_startup_wait_reads_docker_starting_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_STARTING_TIMEOUT", "600")
    assert compose.ready_timeout() == 600
    monkeypatch.setenv("DOCKER_STARTING_TIMEOUT", "vite")
    assert compose.ready_timeout() == compose.READY_TIMEOUT_SECONDS


def test_domain_mode_with_local_tls_skips_acme_and_uses_high_ports() -> None:
    parsed = prod(
        "domain",
        TRAEFIK_LOCAL_TLS="true",
        TRAEFIK_HTTP_PORT="18080",
        TRAEFIK_HTTPS_PORT="18443",
    )
    traefik_service = parsed["services"]["reverse_proxy_traefik_test"]
    assert "18080:80" in traefik_service["ports"]
    assert "18443:443" in traefik_service["ports"]
    assert not any("acme" in line for line in traefik_service["command"])
    assert "./certs/traefik:/certs:ro" in traefik_service["volumes"]
    assert "learnagement_persistent_letsencrypt_test" not in parsed["volumes"]
    assert not any("certresolver" in label for label in labels_of(parsed, "front_php_test"))
