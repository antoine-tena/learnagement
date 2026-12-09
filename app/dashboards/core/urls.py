"""Les adresses publiques que le lanceur pose, prises telles quelles : elles ont leur protocole."""

import os
from urllib.parse import urlsplit


def base_path() -> str:
    """Le préfixe sous lequel Dash se sert : `/dash/` sous le web, sinon `/`."""
    path = urlsplit(os.getenv("FRONT_DASH_URL", "")).path.strip("/")
    return f"/{path}/" if path else "/"


def web_url(path: str = "") -> str:
    """L'adresse d'une page du front PHP."""
    return os.getenv("FRONT_PHP_URL", "").rstrip("/") + path
