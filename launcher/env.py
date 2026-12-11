"""Génération, chargement et propagation des fichiers .env.

`.env` est l'environnement de l'instance. Il est produit à partir de `deploy/env.skeleton`,
des réponses de l'utilisateur (`.env.default`) et des autres parts `.env.<part>` (`.env.git` :
le commit), puis des valeurs de l'environnement choisi (`.env_<env>.env`, copié de
`deploy/env.<env>`). Une part ne redéfinit jamais une clé d'une autre.
"""

import logging
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

import dotenv

from launcher.config import (
    COMPOSE_DIR,
    CONTAINER_APP_DIRS,
    CONTAINERS,
    ENV_FREE_APP_DIRS,
    GREEN,
    NC,
    PROD_ENV,
    RED,
    YELLOW,
)
from launcher.prod_questions import ask_prod_settings
from launcher.public_urls import former_dashboards_url, is_domain_mode, public_urls
from launcher.tools import ask, generate_secret, get_local_ip_and_hostname

logger = logging.getLogger(__name__)

type EnvVars = dict[str, str]

ENV_FILE = Path(".env")
DEFAULT_PART = Path(".env.default")
PART_PATTERN = re.compile(r"^\.env\.([a-z]+)$")
PROXY_SECRET_KEY = "INTERNAL_PROXY_SECRET"
BACKUP_PASSWORD_KEY = "BACKUP_PASSWORD"
API_USER_LOGIN_KEY = "MYSQL_API_USER_LOGIN"
API_USER_PASSWORD_KEY = "MYSQL_API_USER_PASSWORD"
DEFAULT_API_USER_LOGIN = "learnagement_api"


def env_file_of(env: str) -> Path:
    return Path(f".env_{env}.env")


def load_env_file(filepath: str | Path) -> EnvVars:
    """Lit un fichier env, sans ses lignes vides, ses commentaires et ses guillemets."""
    env_vars: EnvVars = {}
    for raw_line in Path(filepath).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        env_vars[key.strip()] = value
    return env_vars


def _quoted(value: str) -> str:
    """La valeur telle que compose et dotenv la relisent : un `$` (hash bcrypt) reste littéral."""
    if "$" in value:
        return f"'{value}'"
    return f'"{value}"' if " " in value else value


def save_env_file(env_vars: EnvVars, filepath: str | Path) -> None:
    """Écrit un fichier .env, avec des guillemets autour des valeurs qui ont des espaces."""
    lines = [f"{key}={_quoted(value)}" for key, value in env_vars.items()]
    Path(filepath).write_text("\n".join(lines) + "\n", encoding="utf-8")


def apply_env_file(env_vars: EnvVars, filepath: str | Path) -> EnvVars:
    """Met à jour les clés déjà présentes avec les valeurs d'un fichier env."""
    file_vars = load_env_file(filepath)
    return {key: file_vars.get(key, value) for key, value in env_vars.items()}


def load_env_parts(directory: Path = Path(".")) -> EnvVars:
    """L'union des parts `.env.<part>` ; une clé définie deux fois est une erreur."""
    env_vars: EnvVars = {}
    for path in sorted(directory.iterdir()):
        if not PART_PATTERN.match(path.name) or not path.is_file():
            continue
        for key, value in load_env_file(path).items():
            if key in env_vars:
                raise ValueError(f"La clé '{key}' de '{path.name}' est déjà définie ailleurs.")
            env_vars[key] = value
    return env_vars


def _new_proxy_secret() -> str:
    return generate_secret("Proxy IP authentifie l'en-tête X-Client-IP").hex()


def _new_backup_password() -> str:
    return generate_secret("Restic Backup Repository Password").hex()


def _new_api_user_password() -> str:
    return generate_secret("MySQL API User Password").hex()


def add_missing_api_mysql_user() -> None:
    """Complète le .env d'une ancienne instance avec le compte MySQL dédié à l'API."""
    current = load_env_file(ENV_FILE)
    additions: list[str] = []
    if current.get(API_USER_LOGIN_KEY) in (None, "", API_USER_LOGIN_KEY):
        additions.append(f"{API_USER_LOGIN_KEY}={DEFAULT_API_USER_LOGIN}")
    if current.get(API_USER_PASSWORD_KEY) in (None, "", API_USER_PASSWORD_KEY):
        additions.append(f"{API_USER_PASSWORD_KEY}={_new_api_user_password()}")
    if not additions:
        return
    written = ENV_FILE.read_text(encoding="utf-8")
    separator = "" if not written or written.endswith("\n") else "\n"
    ENV_FILE.write_text(written + separator + "\n".join(additions) + "\n", encoding="utf-8")
    logger.info("%sAdded API MySQL credentials to %s%s", GREEN, ENV_FILE, NC)


def _add_missing_secret(key: str, generator: Callable[[], str]) -> None:
    """Complète le .env d'une instance créée sans ce secret, sans toucher au reste du fichier.

    La valeur du squelette (le nom de la clé) est publique : elle compte comme absente.
    """
    if load_env_file(ENV_FILE).get(key) not in (None, "", key):
        return
    written = ENV_FILE.read_text(encoding="utf-8")
    separator = "" if not written or written.endswith("\n") else "\n"
    line = f"{separator}{key}={generator()}\n"
    ENV_FILE.write_text(written + line, encoding="utf-8")
    logger.info("%sAdded %s to %s%s", GREEN, key, ENV_FILE, NC)


def add_missing_proxy_secret() -> None:
    """Complète le .env d'une instance créée sans INTERNAL_PROXY_SECRET."""
    _add_missing_secret(PROXY_SECRET_KEY, _new_proxy_secret)


def add_missing_backup_password() -> None:
    """Complète le .env d'une instance créée sans BACKUP_PASSWORD."""
    _add_missing_secret(BACKUP_PASSWORD_KEY, _new_backup_password)


def _instance_secrets() -> EnvVars:
    return {
        "CAS_SERVICE_TOKEN": generate_secret("CAS Generated Encryption Key").hex(),
        "JWT_SIGNING_KEY": generate_secret("LNM Generated Encryption Key").hex(),
        PROXY_SECRET_KEY: _new_proxy_secret(),
        BACKUP_PASSWORD_KEY: _new_backup_password(),
        "NEXTAUTH_SECRET": generate_secret("NextAuth.js Generated Encryption Key").hex(),
        "GLITCHTIP_SECRET_KEY": generate_secret("GlitchTip Generated Secret Key").hex(),
        "GLITCHTIP_DB_PASSWORD": generate_secret("GlitchTip Database Password").hex(),
        "OIDC_CLIENT_SECRET": generate_secret("OIDC Client Secret").hex(),
        "KEYCLOAK_ADMIN_PASSWORD": generate_secret("Keycloak Admin Password").hex(),
    }


def _database_settings(instance_name: str) -> EnvVars:
    return {
        "MYSQL_SERVER": f"learnagement_data_mysql_{instance_name}",
        "MYSQL_ROOT_PASSWORD": ask(
            "MySQL Root password: ", is_secret=True, env_key="ANSWER_MYSQL_ROOT_PASSWORD"
        ),
        "MYSQL_USER_PASSWORD": ask(
            "Give the MySQL User password: ", is_secret=True, env_key="ANSWER_MYSQL_USER_PASSWORD"
        ),
        API_USER_PASSWORD_KEY: _new_api_user_password(),
        "LEARNAGEMENT_ADMINISTRATOR_PASSWORD": ask(
            "Give the Learnagement Administrator password: ",
            is_secret=True,
            env_key="ANSWER_ADMIN_PASSWORD",
        ),
        "BACKEND_PYTHON_DOCKER_URL": f"learnagement_backend_python_{instance_name}",
    }


def generate_base_env(env: str) -> EnvVars:
    """Génère la base de `.env` : le squelette, les valeurs de l'environnement, les secrets.

    L'instance porte le nom de son environnement : `dev` et `prod` ont chacune leurs conteneurs,
    leurs réseaux et leur volume de base. La production demande en plus son mode Traefik.
    """
    env_vars = apply_env_file(load_env_file("deploy/env.skeleton"), env_file_of(env))
    env_vars["INSTANCE_NAME"] = env
    env_vars["COMPOSE_PROJECT_NAME"] = f"learnagement_{env}"
    env_vars.update(_instance_secrets())
    env_vars["INSTANCE_IP"], env_vars["INSTANCE_HOST"] = get_local_ip_and_hostname()
    env_vars.update(_database_settings(env))
    if env == PROD_ENV:
        env_vars.update(ask_prod_settings())
    env_vars.update(public_urls(env_vars, env))
    return env_vars


def without_placeholders(env_vars: EnvVars) -> EnvVars:
    """Retire les variables jamais renseignées : le squelette y met leur propre nom."""
    return {key: value for key, value in env_vars.items() if key != value}


def add_missing_urls() -> None:
    """Met au format actuel les adresses du .env d'une ancienne instance."""
    _move_dashboards_under_the_web()
    _add_instance_protocol()


def _move_dashboards_under_the_web() -> None:
    """En mode `domain`, Dash quitte son sous-domaine, où le cookie de session n'arrive pas."""
    env_vars = load_env_file(ENV_FILE)
    env = env_vars.get("ENV", "dev")
    if not is_domain_mode(env_vars, env):
        return
    if env_vars.get("FRONT_DASH_URL") != former_dashboards_url(env_vars):
        return
    env_vars["FRONT_DASH_URL"] = public_urls(env_vars, env)["FRONT_DASH_URL"]
    save_env_file(env_vars, ENV_FILE)
    logger.info("%sDashboards moved under the web in %s%s", GREEN, ENV_FILE, NC)


def _add_instance_protocol() -> None:
    """Avant `INSTANCE_HOST`, `INSTANCE_URL` était le nom de la machine, sans protocole.

    Il devient l'adresse publique complète, et le nom de la machine passe dans `INSTANCE_HOST`.
    """
    env_vars = load_env_file(ENV_FILE)
    if "://" in env_vars.get("INSTANCE_URL", "://"):
        return
    env_vars.setdefault("INSTANCE_HOST", env_vars["INSTANCE_URL"])
    env_vars.setdefault("INSTANCE_PORT", env_vars.get("FRONT_PHP_PORT", ""))
    env_vars.update(public_urls(env_vars, env_vars.get("ENV", "dev")))
    save_env_file(env_vars, ENV_FILE)
    logger.info("%sINSTANCE_URL of %s now carries its protocol%s", GREEN, ENV_FILE, NC)


def _copy_env_templates() -> None:
    for name in ("dev", "prod", "monitoring"):
        if not env_file_of(name).exists():
            shutil.copy(f"deploy/env.{name}", env_file_of(name))


def _env_dirs() -> list[Path]:
    """Les dossiers qui reçoivent une copie de .env, pour l'environnement en cours.

    En production, seul `deploy/` en reçoit une : le code est dans l'image, qui ne doit jamais
    contenir le .env, et les conteneurs le lisent par `env_file`.
    """
    env = dotenv.dotenv_values(ENV_FILE).get("ENV") or "dev"
    if env == PROD_ENV:
        return [Path(COMPOSE_DIR)]
    app_dirs = (CONTAINER_APP_DIRS[container] for container in CONTAINERS[env])
    return [Path(COMPOSE_DIR), *(Path(app_dir) for app_dir in app_dirs if app_dir)]


def _stale_env_dirs() -> list[Path]:
    """Les dossiers d'application qui ne doivent pas avoir de copie de .env."""
    kept = set(_env_dirs())
    every_dir = (*CONTAINER_APP_DIRS.values(), *ENV_FREE_APP_DIRS)
    return sorted({Path(app_dir) for app_dir in every_dir if app_dir} - kept)


def propagate_env() -> None:
    """Recopie .env dans le dossier de chaque conteneur, et retire les copies de trop."""
    for directory in _env_dirs():
        shutil.copy(ENV_FILE, directory / ".env")
        logger.info("%sCopied: .env -> %s%s", GREEN, directory / ".env", NC)
    for directory in _stale_env_dirs():
        (directory / ".env").unlink(missing_ok=True)


def remove_env_files() -> None:
    """Supprime .env, ses copies et les environnements, pour en générer de nouveaux."""
    if ENV_FILE.exists():
        for directory in _env_dirs():
            (directory / ".env").unlink(missing_ok=True)
    for path in (
        ENV_FILE,
        DEFAULT_PART,
        env_file_of("dev"),
        env_file_of("prod"),
        env_file_of("monitoring"),
    ):
        path.unlink(missing_ok=True)


def _reject_cas_mock_in_prod(env_vars: EnvVars) -> None:
    if env_vars.get("ENV") == PROD_ENV and env_vars.get("CAS_MOCK_ENABLED", "").lower() == "true":
        raise ValueError("CAS_MOCK_ENABLED=true est interdit en production (ENV=prod).")


def generate_env_file(env: str | None) -> None:
    """Crée .env : demande l'environnement s'il manque, puis les réponses de l'instance."""
    if not env:
        print(f"{YELLOW}env file doesn't exist and environment not specified.{NC}")
        env = ask("Give the required environment (alpha lowercase): ", env_key="ANSWER_ENV").lower()
    _copy_env_templates()
    if not env_file_of(env).exists():
        logger.error("%sSpecific env file '%s' doesn't exist%s", RED, env_file_of(env), NC)
        sys.exit(1)
    save_env_file(generate_base_env(env), DEFAULT_PART)
    env_vars = apply_env_file(load_env_parts(), env_file_of(env))
    _reject_cas_mock_in_prod(env_vars)
    save_env_file(without_placeholders(env_vars), ENV_FILE)


def load_env(env: str | None = None) -> None:
    """Génère .env s'il manque, complète celui d'une ancienne instance, propage et charge."""
    if not ENV_FILE.exists():
        generate_env_file(env)
    add_missing_proxy_secret()
    add_missing_backup_password()
    add_missing_api_mysql_user()
    add_missing_urls()
    propagate_env()
    dotenv.load_dotenv(ENV_FILE)
