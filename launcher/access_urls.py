import asyncio
import logging
import os

from launcher.config import GREEN, YELLOW, NC, containers
from launcher.docker import __is_traefik_up


# logging urls
def __env_url(key: str) -> str | None:
    """URL calculée par env.py (absente ou non renseignée => None)."""
    value = os.getenv(key, "")
    return value if value and value != key else None


async def __log_access_urls__():
    """
    Affiche les URLs réellement utilisables, calculées par env.py selon le mode :
      dev          : http://<host>:<port>
      prod/local   : https://<host>:<port>  (accès par port, sans sous-domaine)
      prod/domain  : https://<sous-domaine>.<DOMAIN>
    phpMyAdmin n'est jamais derrière Traefik : 127.0.0.1 uniquement, dans tous les modes.
    """
    running = containers[os.environ["ENV"]]
    mode = os.getenv("TRAEFIK_MODE") or "none"
    with_traefik = mode in ("local", "domain") and "reverse_proxy_traefik" in running

    if with_traefik:
        if await asyncio.to_thread(__is_traefik_up):
            logging.info(f"{GREEN}Traefik is running (dashboard: "
                         f"http://127.0.0.1:{os.getenv('TRAEFIK_API_PORT', '8080')}/dashboard/){NC}")
        else:
            logging.warning(f"{YELLOW}Traefik is not responding, the URLs below may be unreachable{NC}")

    services = [
        ("front_php", "Web app", "FRONT_PHP_URL"),
        ("front_dashplotly", "Dash", "FRONT_DASH_URL"),
        ("front_nextjs", "NextJS", "FRONT_NEXTAUTH_URL"),
    ]
    logging.info(f"{GREEN}Services available on:{NC}")
    for container, label, key in services:
        url = __env_url(key)
        if container in running and url:
            logging.info(f"{GREEN}  - {label:<10} {url}{NC}")
    if "phpmyadmin" in running:
        port = os.environ["PHPMYADMIN_PORT"]
        logging.info(f"{GREEN}  - {'phpMyAdmin':<10} http://127.0.0.1:{port} "
                     f"(from another computer: ssh -L {port}:127.0.0.1:{port} <user>@<server>){NC}")
