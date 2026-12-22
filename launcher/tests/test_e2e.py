"""Le mode E2E jetable : configuration non-interactive, ports hauts et nettoyage."""

import asyncio
import os
from collections.abc import Callable, Coroutine
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from launcher import cli as cli_module
from launcher import db, docker, e2e, env, instance, startup
from launcher.fake_data import FakeDataSize


def test_e2e_cli_forwards_options(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, FakeDataSize, str, bool]] = []
    monkeypatch.setattr(
        e2e,
        "run_e2e",
        lambda mode, size, domain, keep: calls.append((mode, size, domain, keep)),
    )
    result = CliRunner().invoke(
        cli_module.cli, ["e2e", "--mode", "domain", "--size", "medium", "--keep"]
    )
    assert result.exit_code == 0, result.output
    assert calls == [("domain", FakeDataSize.MEDIUM, e2e.DEFAULT_E2E_DOMAIN, True)]


def test_e2e_refuses_running_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(instance, "is_running", lambda: True)
    with pytest.raises(click.ClickException, match="already running"):
        e2e.run_e2e("local")


def test_e2e_refuses_existing_env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(instance, "is_running", lambda: False)
    (tmp_path / ".env").write_text("ENV=dev\n", encoding="utf-8")
    with pytest.raises(click.ClickException, match="Existing instance files"):
        e2e.run_e2e("local")


def test_e2e_domain_mode_uses_high_ports_and_cleans_up(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setattr(instance, "is_running", lambda: False)
    monkeypatch.setattr(env, "ask", lambda *args, **kwargs: "unused")
    for app_dir in ("app/api", "app/dashboards", "app/web", "database"):
        (instance_dir / app_dir).mkdir(parents=True, exist_ok=True)
    (instance_dir / "database/migrations").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(db, "DATA_DIR", instance_dir / "database/data")
    monkeypatch.setattr(db, "INIT_DIR", instance_dir / "database/docker-entrypoint-initdb.d")
    monkeypatch.setattr(db, "SQL_DIR", instance_dir / "database/migrations")

    events: list[str] = []
    monkeypatch.setattr(db, "prepare_initial_data", lambda: events.append("db_init"))
    monkeypatch.setattr(e2e, "generate_traefik_local_cert", lambda: events.append("cert"))
    monkeypatch.setattr(e2e.compose, "write_compose_file", lambda _: events.append("compose"))
    monkeypatch.setattr(docker, "compose_up", lambda opts: events.append(f"up:{opts}"))

    async def fake_wait() -> None:
        events.append("wait")

    async def fake_migrate() -> None:
        events.append("migrate")

    monkeypatch.setattr(db, "migrate_and_seed", fake_migrate)
    monkeypatch.setattr(startup, "prepare_stack", fake_wait)
    monkeypatch.setattr(
        e2e,
        "_run_playwright",
        lambda mode, domain, vars_: events.append(
            f"pw:{mode}:{vars_['FRONT_PHP_URL']}:{vars_['FRONT_DASH_URL']}"
        ),
    )
    monkeypatch.setattr(e2e, "_cleanup_disposable", lambda: events.append("cleanup"))

    e2e.run_e2e("domain", size=FakeDataSize.SMALL, domain="e2e.example.org")

    expected = "pw:domain:https://www.e2e.example.org:18443:https://www.e2e.example.org:18443/dash"
    assert expected in events
    assert events[-1] == "cleanup"


def test_e2e_and_skeleton_mount_dev_null_for_disabled_ade_ical() -> None:
    """[REGRESSION-TEST] T-86/T-92 : montage /dev/null quand ADE_ICAL_SYNC est inactif."""
    skeleton = env.load_env_file(Path("deploy/env.skeleton"))
    assert skeleton["ADE_ICAL_SYNC"] == "false"
    assert skeleton["ADE_ICAL_LINKS_FILE"] == "/dev/null"
    assert e2e.E2E_OVERRIDES["ADE_ICAL_SYNC"] == "false"
    assert e2e.E2E_OVERRIDES["ADE_ICAL_LINKS_FILE"] == "/dev/null"


def test_e2e_never_writes_a_backup_on_the_machine() -> None:
    """[REGRESSION-TEST] T-79 : le dépôt restic d'un passage précédent, chiffré avec un autre mot de
    passe, rendait la sauvegarde malade ; database/backup peut aussi porter de vraies sauvegardes.
    """
    assert e2e.E2E_OVERRIDES["BACKUP"] == "false"


def test_compose_images_use_explicit_registry() -> None:
    """[REGRESSION-TEST] T-79 : Podman refuse les noms d'images courts sans registre."""
    compose_files = [
        *sorted(Path("deploy/compose").glob("*.yml")),
        *sorted(Path("app").glob("*/compose.yaml")),
        *sorted(Path("app").glob("*/service/compose.yaml")),
    ]
    for path in compose_files:
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped.startswith("image:"):
                continue
            image = stripped.removeprefix("image:").strip()
            registry = image.split("/", 1)[0]
            has_registry = "." in registry or ":" in registry or registry == "localhost"
            assert "/" in image and has_registry, (
                f"{path}: image sans préfixe de registre explicite : {image}"
            )


def test_e2e_local_mode_ports_do_not_collide() -> None:
    """[REGRESSION-TEST] T-79 : TRAEFIK_HTTPS_PORT et FRONT_PHP_PORT distincts en mode local."""
    ports = [
        e2e.E2E_OVERRIDES["TRAEFIK_HTTP_PORT"],
        e2e.E2E_OVERRIDES["TRAEFIK_HTTPS_PORT"],
        e2e.E2E_OVERRIDES["TRAEFIK_API_PORT"],
        e2e.E2E_OVERRIDES["FRONT_PHP_PORT"],
        e2e.E2E_OVERRIDES["FRONT_DASH_PORT"],
        e2e.E2E_OVERRIDES["PHPMYADMIN_PORT"],
    ]
    assert len(ports) == len(set(ports)), f"Ports E2E en collision : {ports}"


def test_e2e_prepares_the_accounts_like_a_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """[REGRESSION-TEST] T-79 : sans compte MySQL de l'API, aucune connexion n'aboutissait."""
    events: list[str] = []

    def record(name: str) -> Callable[[], Coroutine[None, None, None]]:
        async def step() -> None:
            events.append(name)

        return step

    for step in ("wait_for_mysql_healthy", "ensure_api_user_with_retry"):
        monkeypatch.setattr(db, step, record(step))
    for step in ("sync_secondary_key_views_with_retry", "create_administrator_with_retry"):
        monkeypatch.setattr(db, step, record(step))
    monkeypatch.setattr(startup.compose, "wait_for_all_ready", record("wait_for_all_ready"))
    monkeypatch.setattr(startup, "log_access_urls", lambda: events.append("urls"))

    asyncio.run(startup.prepare_stack())

    assert events == [
        "wait_for_mysql_healthy",
        "ensure_api_user_with_retry",
        "sync_secondary_key_views_with_retry",
        "create_administrator_with_retry",
        "wait_for_all_ready",
        "urls",
    ]
