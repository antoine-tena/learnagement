"""Instance jetable avec jeu fictif et parcours Playwright de bout en bout."""

import asyncio
import logging
import os
import shutil
import subprocess
from pathlib import Path

import click
import dotenv

from launcher import compose, db, docker, env, instance, security
from launcher.access_urls import log_access_urls
from launcher.config import CONTAINERS, GREEN, NC, PROD_ENV
from launcher.fake_data import FakeDataSize
from launcher.fake_data.install import write_fake_data
from launcher.local_cert import generate_traefik_local_cert
from launcher.public_urls import public_urls

logger = logging.getLogger(__name__)

E2E_DIR = Path("tests/e2e")
# Lignes de chaque conteneur affichées quand le parcours échoue : la CI n'a que ce journal
E2E_LOG_TAIL_LINES = 50
DEFAULT_E2E_DOMAIN = "e2e.learnagement.test"
E2E_OVERRIDES = {
    "TRAEFIK_HTTP_PORT": "18080",
    "TRAEFIK_HTTPS_PORT": "18443",
    "TRAEFIK_API_PORT": "18081",
    "TRAEFIK_LOCAL_TLS": "true",
    "FRONT_PHP_PORT": "18444",
    "FRONT_DASH_PORT": "18050",
    "INSTANCE_PORT": "18444",
    "PHPMYADMIN_PORT": "18880",
    "ADE_ICAL_SYNC": "false",
    "ADE_ICAL_LINKS_FILE": "/dev/null",
    # Instance jetable : aucune sauvegarde, ni dans database/backup ni vers un dépôt
    "BACKUP": "false",
}
DEFAULT_ANSWERS = {
    "ANSWER_MYSQL_ROOT_PASSWORD": "e2e-mysql-root-password",
    "ANSWER_MYSQL_USER_PASSWORD": "e2e-mysql-user-password",
    "ANSWER_ADMIN_PASSWORD": "e2e-admin-password",
}


def _set_answers(mode: str, domain: str, size: FakeDataSize) -> None:
    os.environ["ANSWER_TRAEFIK_MODE"] = mode
    os.environ["ANSWER_DOMAIN"] = domain
    os.environ["ANSWER_ACME_EMAIL"] = f"e2e@{domain}"
    os.environ["ANSWER_FAKE_DATA"] = size.value
    for key, value in DEFAULT_ANSWERS.items():
        os.environ.setdefault(key, value)


def _apply_e2e_env() -> dict[str, str]:
    """Génère `.env` en `prod` puis applique les ports hauts et le certificat local."""
    env.load_env(PROD_ENV)
    env_vars = env.load_env_file(env.ENV_FILE) | E2E_OVERRIDES
    env_vars.update(public_urls(env_vars, PROD_ENV))
    env.save_env_file(env_vars, env.ENV_FILE)
    env.propagate_env()
    dotenv.load_dotenv(env.ENV_FILE, override=True)
    os.environ.update(env_vars)
    return env_vars


async def _wait_for_stack() -> None:
    await db.wait_for_mysql_healthy()
    await db.create_administrator_with_retry()
    await compose.wait_for_all_ready()
    await asyncio.to_thread(log_access_urls)


def _cleanup_disposable() -> None:
    subprocess.run([*docker.compose_command(), "down", "-v"], cwd=docker.DOCKER_DIR, check=False)
    shutil.rmtree(db.DATA_DIR, ignore_errors=True)
    shutil.rmtree(db.INIT_DIR, ignore_errors=True)
    docker.COMPOSE_FILE.unlink(missing_ok=True)
    env.remove_env_files()


def _run_playwright(mode: str, domain: str, env_vars: dict[str, str]) -> None:
    test_env = {
        **os.environ,
        "E2E_MODE": mode,
        "E2E_WEB_URL": env_vars["FRONT_PHP_URL"],
        "E2E_DASH_URL": env_vars["FRONT_DASH_URL"],
        "E2E_DOMAIN": domain,
    }
    subprocess.run(
        ["uv", "run", "--project", str(E2E_DIR), "pytest", str(E2E_DIR)],
        env=test_env,
        check=True,
    )


def _generate_missing_certificates(env_vars: dict[str, str]) -> list[Path]:
    """Les certificats que `python -m launcher.security` pose d'ordinaire : une machine neuve n'en a
    pas, et l'API, Dash et le web ne démarrent pas sans eux. Rend les dossiers remplis ici.
    """
    internal = Path(env_vars["SSL_INTERNAL_DIR"])
    external = Path(env_vars["SSL_EXTERNAL_DIR"])
    missing = [path for path in (internal, external) if not (path / "cert.pem").exists()]
    if internal in missing:
        security.generate_internal_cert(str(internal))
    if external in missing:
        host, address = env_vars["INSTANCE_HOST"], env_vars["INSTANCE_IP"]
        security.generate_external_cert(host, address, str(external))
    return missing


def _remove_certificates(cert_dirs: list[Path]) -> None:
    for cert_dir in cert_dirs:
        for name in ("cert.pem", "key.pem"):
            (cert_dir / name).unlink(missing_ok=True)


def _show_container_logs() -> None:
    command = [*docker.compose_command(), "logs", "--tail", str(E2E_LOG_TAIL_LINES)]
    subprocess.run(command, cwd=docker.DOCKER_DIR, check=False)


def _prepare_instance(mode: str, domain: str, size: FakeDataSize) -> dict[str, str]:
    """Les fichiers de l'instance jetable : .env, données fictives, certificats Traefik, compose."""
    _set_answers(mode, domain, size)
    env_vars = _apply_e2e_env()
    db.prepare_init_files()
    write_fake_data(db.DATA_DIR, size)
    db.prepare_initial_data()
    generate_traefik_local_cert()
    compose.write_compose_file(CONTAINERS[PROD_ENV])
    return env_vars


def _start_and_walk(mode: str, domain: str, env_vars: dict[str, str]) -> None:
    logger.info("%sStarting disposable E2E instance (%s mode)%s", GREEN, mode, NC)
    try:
        asyncio.run(db.migrate_and_seed())
        docker.compose_up(["-d", "--build"])
        asyncio.run(_wait_for_stack())
        _run_playwright(mode, domain, env_vars)
    except Exception:
        _show_container_logs()
        raise


def run_e2e(
    mode: str,
    size: FakeDataSize = FakeDataSize.SMALL,
    domain: str = DEFAULT_E2E_DOMAIN,
    keep: bool = False,
) -> None:
    """Lance une instance jetable (`local` ou `domain`), exécute Playwright puis nettoie."""
    if instance.is_running():
        raise click.ClickException("An instance is already running; stop it first.")
    if env.ENV_FILE.exists() or db.DATA_DIR.exists():
        raise click.ClickException(
            "Existing instance files detected (.env or database/data); "
            "run on a clean workspace or reset first."
        )

    env_vars = _prepare_instance(mode, domain, size)
    created_cert_dirs = _generate_missing_certificates(env_vars)
    try:
        _start_and_walk(mode, domain, env_vars)
    finally:
        if not keep:
            _cleanup_disposable()
            _remove_certificates(created_cert_dirs)
