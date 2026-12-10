"""Les adresses où l'instance répond, dites à la fin du démarrage.

Avec Traefik, ce sont les routes qu'il publie (son API, lue sur la machine) ; sans lui, les
adresses de `.env`.
"""

import json
import logging
import os
import re
import urllib.error
import urllib.request

from launcher.config import CONTAINERS, GREEN, NC, YELLOW

logger = logging.getLogger(__name__)

HTTP_OK = 200
REQUEST_TIMEOUT_SECONDS = 2.0
DEFAULT_API_PORT = "8080"
INTERNAL_PROVIDER = "internal"
ENABLED_STATUS = "enabled"
HOST_RULE = re.compile(r"Host\(\s*((?:`[^`]+`\s*,?\s*)+)\)")
HOST_NAME = re.compile(r"`([^`]+)`")


def traefik_api_url() -> str:
    """L'API de Traefik, publiée sur la machine seulement : jamais autre chose que 127.0.0.1."""
    return f"http://127.0.0.1:{os.environ.get('TRAEFIK_API_PORT') or DEFAULT_API_PORT}"


def http_get(url: str) -> tuple[int, str] | None:
    """La réponse de `url` (code et corps), ou None quand elle ne répond pas."""
    try:
        with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        return None


def is_traefik_up() -> bool:
    """Traefik répond à sa sonde /ping."""
    reply = http_get(f"{traefik_api_url()}/ping")
    return reply is not None and reply[0] == HTTP_OK


def extract_hosts(rule: str) -> list[str]:
    """Les hôtes d'une règle : Host(`a.fr`) || Host(`b.fr`, `c.fr`)."""
    return [name for group in HOST_RULE.findall(rule) for name in HOST_NAME.findall(group)]


def parse_routers(body: str) -> list[dict[str, object]]:
    """Les routes de l'API de Traefik : une liste d'objets, sinon rien."""
    try:
        routers = json.loads(body)
    except json.JSONDecodeError:
        return []
    if not isinstance(routers, list):
        return []
    return [router for router in routers if isinstance(router, dict)]


def traefik_urls() -> list[str]:
    """Les adresses des routes actives de Traefik, hors celles qu'il porte pour lui-même."""
    reply = http_get(f"{traefik_api_url()}/api/http/routers")
    if reply is None or reply[0] != HTTP_OK:
        return []
    urls: set[str] = set()
    for router in parse_routers(reply[1]):
        if router.get("provider") == INTERNAL_PROVIDER or router.get("status") != ENABLED_STATUS:
            continue
        scheme = "https" if "tls" in router else "http"
        urls.update(f"{scheme}://{host}" for host in extract_hosts(str(router.get("rule", ""))))
    return sorted(urls)


def log_access_urls() -> None:
    """Dit où l'application répond : les routes de Traefik, sinon les adresses du .env."""
    if is_traefik_up():
        urls = traefik_urls()
        if urls:
            logger.info("%sTraefik is running, services available on:%s", GREEN, NC)
            for url in urls:
                logger.info("%s  - %s%s", GREEN, url, NC)
            return
        logger.warning(
            "%sTraefik is up but no routers found, falling back to .env URLs%s", YELLOW, NC
        )
    logger.info("%sWeb Apps runs on: %s%s", GREEN, os.environ["INSTANCE_URL"], NC)
    if "phpmyadmin" in CONTAINERS[os.environ["ENV"]]:
        logger.info(
            "%sPHPMyAdmin runs on: http://127.0.0.1:%s%s", GREEN, os.environ["PHPMYADMIN_PORT"], NC
        )
    if "glitchtip" in CONTAINERS[os.environ["ENV"]] and os.environ.get("GLITCHTIP_PORT"):
        logger.info(
            "%sGlitchTip runs on: http://127.0.0.1:%s%s", GREEN, os.environ["GLITCHTIP_PORT"], NC
        )
