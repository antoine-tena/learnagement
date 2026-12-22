"""`lab run` : les réglages du temps de l'essai, sur `https://<nom>.localhost`."""

import os
from pathlib import Path

import click
import pytest

from launcher import lab_run
from launcher.env_propagation import load_learnagement_manifest

ROOTLESS_PORT_FLOOR = 1024
FRESH_DEV_ENV = {"ENV": "dev", "TRAEFIK_MODE": "none", "INSTANCE_HOST": "192.0.2.10"}


def test_fresh_dev_instance_gets_traefik_on_localhost() -> None:
    overrides = lab_run.lab_env_overrides(FRESH_DEV_ENV, port_floor=0)

    assert overrides == {"TRAEFIK_MODE": "local", "DOMAIN": "localhost"}


def test_rootless_engine_gets_ports_it_can_bind() -> None:
    env_vars = {**FRESH_DEV_ENV, "TRAEFIK_HTTP_PORT": "80", "TRAEFIK_HTTPS_PORT": "443"}

    overrides = lab_run.lab_env_overrides(env_vars, port_floor=ROOTLESS_PORT_FLOOR)

    assert overrides["TRAEFIK_HTTP_PORT"] == "18080"
    assert overrides["TRAEFIK_HTTPS_PORT"] == "18443"


def test_chosen_traefik_settings_are_kept() -> None:
    env_vars = {
        "ENV": "dev",
        "TRAEFIK_MODE": "domain",
        "DOMAIN": "recette.example.org",
        "TRAEFIK_HTTP_PORT": "8000",
        "TRAEFIK_HTTPS_PORT": "8443",
    }

    assert lab_run.lab_env_overrides(env_vars, port_floor=ROOTLESS_PORT_FLOOR) == {}


def test_port_floor_only_binds_rootless_podman(tmp_path: Path) -> None:
    sysctl = tmp_path / "ip_unprivileged_port_start"
    sysctl.write_text("1024\n", encoding="utf-8")

    assert lab_run.unprivileged_port_floor("podman", user_id=1000, sysctl=sysctl) == 1024
    assert lab_run.unprivileged_port_floor("podman", user_id=0, sysctl=sysctl) == 0
    assert lab_run.unprivileged_port_floor("docker", user_id=1000, sysctl=sysctl) == 0


def test_env_file_is_restored_after_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DOMAIN", raising=False)
    original = "ENV=dev\nINSTANCE_NAME=dev\nTRAEFIK_MODE=none\n"
    Path(".env").write_text(original, encoding="utf-8")

    with lab_run.temporary_env({"TRAEFIK_MODE": "local", "DOMAIN": "localhost"}):
        web_env = Path("deploy/.env.web").read_text(encoding="utf-8")
        assert "TRAEFIK_MODE=local" in web_env
        assert "DOMAIN=localhost" in web_env

    assert "DOMAIN" not in os.environ
    assert Path(".env").read_text(encoding="utf-8") == original
    assert "TRAEFIK_MODE=none" in Path("deploy/.env.web").read_text(encoding="utf-8")


def test_web_receives_the_traefik_https_port() -> None:
    manifest = load_learnagement_manifest()

    assert "web" in manifest.variables["TRAEFIK_HTTPS_PORT"].containers


def test_lab_run_refuses_a_production_instance() -> None:
    with pytest.raises(click.ClickException, match="production"):
        lab_run.refuse_unsafe_instance({"ENV": "prod"}, is_running=False)


def test_lab_run_refuses_to_stop_a_running_instance() -> None:
    with pytest.raises(click.ClickException, match="tourne déjà"):
        lab_run.refuse_unsafe_instance({"ENV": "dev"}, is_running=True)
