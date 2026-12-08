"""Une instance de test : le squelette et les valeurs de chaque environnement, dans un dossier."""

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from launcher import compose, env

ROOT = Path(__file__).resolve().parents[2]
ANSWERS = {
    "ANSWER_TRAEFIK_MODE": "local",
    "ANSWER_DOMAIN": "learn.example.org",
    "ANSWER_ACME_EMAIL": "ops@learn.example.org",
    "ANSWER_PMA_USER": "admin",
    "ANSWER_PMA_PASSWORD": "pma-test-password",
}


@pytest.fixture
def instance_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un dossier de travail avec `deploy/env.*` copiés, et les questions qui reçoivent un test."""
    shutil.copytree(ROOT / "deploy", tmp_path / "deploy", ignore=shutil.ignore_patterns("certs"))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(env, "ask", lambda *args, **kwargs: "test-password")
    monkeypatch.setattr(env, "get_local_ip_and_hostname", lambda: ("192.0.2.1", "test.invalid"))
    for key, value in ANSWERS.items():
        monkeypatch.setenv(key, value)
    return tmp_path


type Generator = Callable[[str], dict[str, str]]


@pytest.fixture
def generate(instance_dir: Path) -> Generator:
    """Génère les variables d'un environnement, comme `generate-env`."""

    def generate_for(env_name: str) -> dict[str, str]:
        env._copy_env_templates()
        return env.generate_base_env(env_name)

    return generate_for


def compose_variables(**overrides: str) -> dict[str, str]:
    """Les variables d'une instance de dev ; `overrides` change celles d'un test."""
    variables = dict.fromkeys(compose.COMPOSE_VARIABLES, "x") | {
        "INSTANCE_NAME": "test",
        "ENV": "dev",
        "USERNS_MODE": "host",
        "INSTANCE_PROTOCOL": "http",
        "INSTANCE_HOST": "test.invalid",
        "DOMAIN": "learn.example.org",
        "ACME_EMAIL": "ops@learn.example.org",
        "PMA_BASICAUTH": "admin:$2y$12$hash",
        "DOCKER_SOCKET_PATH": "/run/test/podman.sock",
        "FRONT_SUBNET": "172.28.0.0/24",
        "TRAEFIK_FRONT_IP": "172.28.0.2",
        "TRAEFIK_API_PORT": "8080",
        "FRONT_PHP_PORT": "40080",
        "FRONT_DASH_PORT": "48050",
        "PHPMYADMIN_PORT": "48080",
        "FRONT_PHP_SUBDOMAIN": "www",
        "FRONT_DASH_SUBDOMAIN": "dash",
    }
    return variables | overrides
