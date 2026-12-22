"""Génération et ajout des secrets dans `.env`."""

import logging
from collections.abc import Callable
from pathlib import Path

from launcher.config import GREEN, NC
from launcher.secrets_state import ROTATED_AT_KEY, now_stamp
from launcher.tools import generate_secret

logger = logging.getLogger(__name__)

PROXY_SECRET_KEY = "INTERNAL_PROXY_SECRET"
BACKUP_PASSWORD_KEY = "BACKUP_PASSWORD"
QDRANT_API_KEY_KEY = "QDRANT_API_KEY"
API_USER_LOGIN_KEY = "MYSQL_API_USER_LOGIN"
API_USER_PASSWORD_KEY = "MYSQL_API_USER_PASSWORD"
DEFAULT_API_USER_LOGIN = "learnagement_api"


def _new_proxy_secret() -> str:
    return generate_secret("Proxy IP authentifie l'en-tête X-Client-IP").hex()


def _new_backup_password() -> str:
    return generate_secret("Restic Backup Repository Password").hex()


def _new_qdrant_api_key() -> str:
    return generate_secret("Qdrant Vector Store API Key").hex()


def _new_api_user_password() -> str:
    return generate_secret("MySQL API User Password").hex()


def add_missing_api_mysql_user(
    env_file: Path,
    load_env_file_fn: Callable[[Path], dict[str, str]],
) -> None:
    """Complète le .env d'une ancienne instance avec le compte MySQL dédié à l'API."""
    current = load_env_file_fn(env_file)
    additions: list[str] = []
    if current.get(API_USER_LOGIN_KEY) in (None, "", API_USER_LOGIN_KEY):
        additions.append(f"{API_USER_LOGIN_KEY}={DEFAULT_API_USER_LOGIN}")
    if current.get(API_USER_PASSWORD_KEY) in (None, "", API_USER_PASSWORD_KEY):
        additions.append(f"{API_USER_PASSWORD_KEY}={_new_api_user_password()}")
    if not additions:
        return
    written = env_file.read_text(encoding="utf-8")
    separator = "" if not written or written.endswith("\n") else "\n"
    env_file.write_text(written + separator + "\n".join(additions) + "\n", encoding="utf-8")
    logger.info("%sAdded API MySQL credentials to %s%s", GREEN, env_file, NC)


def add_missing_secret(
    env_file: Path,
    load_env_file_fn: Callable[[Path], dict[str, str]],
    key: str,
    generator: Callable[[], str],
) -> None:
    """Complète le .env d'une instance créée sans ce secret, sans toucher au reste du fichier."""
    if load_env_file_fn(env_file).get(key) not in (None, "", key):
        return
    written = env_file.read_text(encoding="utf-8")
    separator = "" if not written or written.endswith("\n") else "\n"
    line = f"{separator}{key}={generator()}\n"
    env_file.write_text(written + line, encoding="utf-8")
    logger.info("%sAdded %s to %s%s", GREEN, key, env_file, NC)


def instance_secrets() -> dict[str, str]:
    """Génère les secrets d'une nouvelle instance."""
    return {
        "CAS_SERVICE_TOKEN": generate_secret("CAS Generated Encryption Key").hex(),
        "JWT_SIGNING_KEY": generate_secret("LNM Generated Encryption Key").hex(),
        PROXY_SECRET_KEY: _new_proxy_secret(),
        BACKUP_PASSWORD_KEY: _new_backup_password(),
        QDRANT_API_KEY_KEY: _new_qdrant_api_key(),
        "NEXTAUTH_SECRET": generate_secret("NextAuth.js Generated Encryption Key").hex(),
        "GLITCHTIP_SECRET_KEY": generate_secret("GlitchTip Generated Secret Key").hex(),
        "GLITCHTIP_DB_PASSWORD": generate_secret("GlitchTip Database Password").hex(),
        "OIDC_CLIENT_SECRET": generate_secret("OIDC Client Secret").hex(),
        "KEYCLOAK_ADMIN_PASSWORD": generate_secret("Keycloak Admin Password").hex(),
        # L'âge des secrets, que `doctor` rappelle
        ROTATED_AT_KEY: now_stamp(),
    }
