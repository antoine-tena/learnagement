"""Propagation des environnements filtrés par conteneur via `env_manifest`."""

import logging
import sys
from pathlib import Path

from launcher.config import (
    COMPOSE_DIR,
    COMPOSE_FRAGMENTS,
    CONTAINER_APP_DIRS,
    CONTAINERS,
    GREEN,
    NC,
    PROD_ENV,
    engine_containers,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_MANIFEST_SRC = REPO_ROOT / "packages" / "env_manifest" / "src"
DEFAULT_MANIFEST_PATH = REPO_ROOT / "deploy" / "env.manifest.toml"

if str(ENV_MANIFEST_SRC) not in sys.path:
    sys.path.insert(0, str(ENV_MANIFEST_SRC))

from env_manifest import (  # noqa: E402
    DEFAULT_FILENAME_TEMPLATE,
    EnvManifest,
    load_manifest,
    parse_dotenv,
    render_all_containers,
    write_env_file,
)

logger = logging.getLogger(__name__)


def load_learnagement_manifest(path: Path = DEFAULT_MANIFEST_PATH) -> EnvManifest:
    """Charge le manifeste déclaratif des variables de Learnagement."""
    return load_manifest(path)


def container_env_filename(container: str) -> str:
    """Nom du fichier d'environnement généré pour un conteneur sous `deploy/`."""
    return DEFAULT_FILENAME_TEMPLATE.format(container=container)


def _remove_stale_container_files(compose_dir: Path, active: set[str]) -> None:
    for container in COMPOSE_FRAGMENTS:
        if container not in active:
            (compose_dir / container_env_filename(container)).unlink(missing_ok=True)


def _write_dev_app_envs(
    rendered: dict[str, dict[str, str]],
    env_name: str,
) -> None:
    if env_name == PROD_ENV:
        return
    for container, env_vars in rendered.items():
        app_dir = CONTAINER_APP_DIRS.get(container)
        if not app_dir:
            continue
        target = Path(app_dir) / ".env"
        write_env_file(env_vars, target)
        logger.info("%sWritten filtered env: %s%s", GREEN, target, NC)


def propagate_container_envs(
    env_file: Path,
    env_name: str,
    compose_dir: Path = Path(COMPOSE_DIR),
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
) -> dict[str, Path]:
    """Génère les fichiers `.env.<conteneur>` minimaux pour l'environnement actif."""
    manifest = load_learnagement_manifest(manifest_path)
    source = parse_dotenv(env_file)
    db_engine = source.get("DB_ENGINE", "mysql").strip().lower()
    active = engine_containers(list(CONTAINERS.get(env_name, ())), db_engine)
    rendered = render_all_containers(manifest, source, containers=active, profile=env_name)
    written: dict[str, Path] = {}
    for container, env_vars in rendered.items():
        target = compose_dir / container_env_filename(container)
        written[container] = write_env_file(env_vars, target)
        logger.info("%sGenerated container env: %s%s", GREEN, target, NC)
    _remove_stale_container_files(compose_dir, set(active))
    _write_dev_app_envs(rendered, env_name)
    return written


def remove_container_env_files(compose_dir: Path = Path(COMPOSE_DIR)) -> None:
    """Supprime tous les fichiers `.env.<conteneur>` générés sous `deploy/`."""
    for container in COMPOSE_FRAGMENTS:
        (compose_dir / container_env_filename(container)).unlink(missing_ok=True)
