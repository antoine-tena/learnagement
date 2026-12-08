"""Ce que la production demande en plus : le mode Traefik, le domaine, l'accès à phpMyAdmin."""

from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from launcher.config import NC, YELLOW
from launcher.tools import ask

type EnvVars = dict[str, str]

# Sans terminal (CI, script), chaque question se lit dans ANSWER_<NOM> : un nom à part, pour ne
# jamais lire les valeurs d'un .env d'un autre environnement restées dans l'environnement du shell
MODE_LOCAL = "local"
MODE_DOMAIN = "domain"
MODES = (MODE_LOCAL, MODE_DOMAIN)
LOCAL_DOMAIN = "localhost"
DEFAULT_PMA_USER = "admin"
BCRYPT_PREFIX = "$2b$"
# Traefik lit le préfixe `$2y$` que la bibliothèque Python écrit `$2b$`
TRAEFIK_BCRYPT_PREFIX = "$2y$"

password_hash = PasswordHash((BcryptHasher(),))


def generate_basic_auth(user: str, password: str) -> str:
    """La ligne `user:hash` du BasicAuth de Traefik."""
    hashed = password_hash.hash(password).replace(BCRYPT_PREFIX, TRAEFIK_BCRYPT_PREFIX, 1)
    return f"{user}:{hashed}"


def ask_traefik_mode() -> str:
    """Le mode Traefik de la production, redemandé tant qu'il est invalide."""
    while True:
        mode = ask("Traefik mode ([local], domain): ", env_key="ANSWER_TRAEFIK_MODE") or MODE_LOCAL
        mode = mode.strip().lower()
        if mode in MODES:
            return mode
        print(f"{YELLOW}Invalid mode '{mode}', expected 'local' or 'domain'{NC}")


def ask_prod_settings() -> EnvVars:
    """Les réponses propres à la production : mode, domaine, mail ACME, accès à phpMyAdmin."""
    mode = ask_traefik_mode()
    settings = {"TRAEFIK_MODE": mode, "DOMAIN": LOCAL_DOMAIN}
    if mode == MODE_DOMAIN:
        settings["DOMAIN"] = ask("App domain (ex: learnagement.fr): ", env_key="ANSWER_DOMAIN")
        settings["ACME_EMAIL"] = ask(
            "ACME mail (ex: admin@example.org): ", env_key="ANSWER_ACME_EMAIL"
        )
    user = ask("phpMyAdmin BasicAuth user [admin]: ", env_key="ANSWER_PMA_USER") or DEFAULT_PMA_USER
    password = ask("phpMyAdmin BasicAuth password: ", is_secret=True, env_key="ANSWER_PMA_PASSWORD")
    settings["PMA_BASICAUTH"] = generate_basic_auth(user, password)
    return settings
