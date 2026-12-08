"""L'adresse du client réel, pour compter la limite de débit par personne et non par proxy.

`X-Forwarded-For` n'est lu que si la requête porte `X-Proxy-Token` égal au secret partagé avec
le front PHP (`PROXY_SHARED_SECRET`). Les adresses ne suffisent pas : par le port publié de l'API,
le relais de podman ou de docker arrive avec une adresse du réseau même des conteneurs. Sans le
secret, l'en-tête est ignoré : un client ne choisit pas son compteur. Le front PHP pose l'adresse
du client seule, la dernière de la liste.
"""

import secrets
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings
from starlette.requests import Request

FORWARDED_FOR_HEADER = "x-forwarded-for"
PROXY_TOKEN_HEADER = "x-proxy-token"
UNKNOWN_CLIENT = "unknown"


class ProxySettings(BaseSettings):
    proxy_shared_secret: SecretStr | None = None


@lru_cache
def proxy_settings() -> ProxySettings:
    return ProxySettings()


def is_trusted_proxy(presented_token: str | None, secret: SecretStr | None) -> bool:
    """Vrai si la requête vient du front PHP : elle présente le secret partagé."""
    if not presented_token or secret is None or not secret.get_secret_value():
        return False
    # En octets : compare_digest refuse un texte accentué, et un en-tête en porte librement.
    return secrets.compare_digest(presented_token.encode(), secret.get_secret_value().encode())


def client_address_from(
    peer: str, forwarded_for: str | None, presented_token: str | None, secret: SecretStr | None
) -> str:
    """Le client réel : la dernière adresse de `X-Forwarded-For` si le proxy est reconnu."""
    if not forwarded_for or not is_trusted_proxy(presented_token, secret):
        return peer
    hops = [hop.strip() for hop in forwarded_for.split(",") if hop.strip()]
    return hops[-1] if hops else peer


def client_address(request: Request) -> str:
    """Clé de la limite de débit : l'adresse du client réel."""
    return client_address_from(
        request.client.host if request.client else UNKNOWN_CLIENT,
        request.headers.get(FORWARDED_FOR_HEADER),
        request.headers.get(PROXY_TOKEN_HEADER),
        proxy_settings().proxy_shared_secret,
    )
