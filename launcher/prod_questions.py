"""Ce que la production demande en plus : le mode Traefik et le domaine."""

from launcher.config import NC, YELLOW
from launcher.tools import ask

type EnvVars = dict[str, str]

# Sans terminal (CI, script), chaque question se lit dans ANSWER_<NOM> : un nom à part, pour ne
# jamais lire les valeurs d'un .env d'un autre environnement restées dans l'environnement du shell
MODE_LOCAL = "local"
MODE_DOMAIN = "domain"
MODES = (MODE_LOCAL, MODE_DOMAIN)
LOCAL_DOMAIN = "localhost"


def ask_traefik_mode() -> str:
    """Le mode Traefik de la production, redemandé tant qu'il est invalide."""
    while True:
        mode = ask("Traefik mode ([local], domain): ", env_key="ANSWER_TRAEFIK_MODE") or MODE_LOCAL
        mode = mode.strip().lower()
        if mode in MODES:
            return mode
        print(f"{YELLOW}Invalid mode '{mode}', expected 'local' or 'domain'{NC}")


def ask_prod_settings() -> EnvVars:
    """Les réponses propres à la production : mode, domaine, mail ACME."""
    mode = ask_traefik_mode()
    settings = {"TRAEFIK_MODE": mode, "DOMAIN": LOCAL_DOMAIN}
    if mode == MODE_DOMAIN:
        settings["DOMAIN"] = ask("App domain (ex: learnagement.fr): ", env_key="ANSWER_DOMAIN")
        settings["ACME_EMAIL"] = ask(
            "ACME mail (ex: admin@example.org): ", env_key="ANSWER_ACME_EMAIL"
        )
    return settings
