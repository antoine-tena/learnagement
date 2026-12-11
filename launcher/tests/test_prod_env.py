"""Le .env de la production : aucune copie sous le code des applications, ni placeholder."""

import os
from pathlib import Path

import pytest

from launcher import env


@pytest.fixture
def prod_instance(instance_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args, **kwargs: True)
    for app_dir in ("app/api", "app/assistant", "app/dashboards", "app/web"):
        (instance_dir / app_dir).mkdir(parents=True)
        (instance_dir / app_dir / ".env").write_text("STALE=1\n", encoding="utf-8")
    env.load_env("prod")
    return instance_dir


def test_the_production_env_is_copied_to_deploy_only(prod_instance: Path) -> None:
    assert (prod_instance / "deploy" / ".env").is_file()
    for app_dir in ("app/api", "app/assistant", "app/dashboards", "app/web"):
        assert not (prod_instance / app_dir / ".env").exists()


def test_the_production_env_has_no_placeholder(prod_instance: Path) -> None:
    written = env.load_env_file(prod_instance / ".env")
    assert [key for key, value in written.items() if key == value] == []
    assert written["ENV"] == "prod"
    assert written["INSTANCE_NAME"] == "prod"
    assert written["TRAEFIK_MODE"] == "local"


def test_the_signing_key_is_long_enough_for_dash(prod_instance: Path) -> None:
    written = env.load_env_file(prod_instance / ".env")
    assert len(written["JWT_SIGNING_KEY"]) >= 32  # Dash refuse de démarrer avec moins
    assert written["INSTANCE_URL"].startswith("https://")  # le web lit le protocole dans l'URL


def test_the_development_env_is_copied_to_the_applications(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args, **kwargs: True)
    for app_dir in (
        "app/api",
        "app/assistant",
        "app/dashboards",
        "database",
        "lab/javascript/nextjs",
    ):
        (instance_dir / app_dir).mkdir(parents=True)
    env.load_env("dev")
    assert (instance_dir / "app/api" / ".env").is_file()


def test_switching_to_production_regenerates_the_instance(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from launcher import instance

    leftovers = ("ENV", "INSTANCE_NAME", "COMPOSE_PROJECT_NAME")  # d'un autre test
    clean = {key: value for key, value in os.environ.items() if key not in leftovers}
    monkeypatch.setattr(os, "environ", clean)
    for app_dir in (
        "app/api",
        "app/assistant",
        "app/dashboards",
        "app/web",
        "database",
        "lab/javascript/nextjs",
    ):
        (instance_dir / app_dir).mkdir(parents=True)
    env.load_env("dev")
    assert os.environ["INSTANCE_NAME"] == "dev"
    instance.switch_env("prod")
    switched = env.load_env_file(instance_dir / ".env")
    assert switched["ENV"] == "prod"
    assert switched["INSTANCE_NAME"] == "prod"
    assert switched["INSTANCE_URL"] == "https://test.invalid:8443"
    assert os.environ["INSTANCE_NAME"] == "prod"
    assert not (instance_dir / "app/api/.env").exists()


def test_production_rejects_cas_mock_enabled(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args, **kwargs: True)
    (instance_dir / "deploy" / "env.prod").write_text(
        "ENV=prod\nCAS_MOCK_ENABLED=true\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="CAS_MOCK_ENABLED"):
        env.generate_env_file("prod")
    assert not (instance_dir / ".env").exists()
