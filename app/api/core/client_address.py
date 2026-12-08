"""L'adresse du client réel, pour compter les limites par personne et non par proxy.

L'en-tête `X-Client-IP` n'est lu que si la requête porte `X-Internal-Token` égal au secret
partagé avec le front PHP (`INTERNAL_PROXY_SECRET`). Les adresses ne suffisent pas : par le port
publié de l'API, le relais de podman ou de docker arrive avec une adresse du réseau même des
conteneurs. Sans le secret, l'en-tête est ignoré : un client ne choisit pas son compteur.
L'adresse annoncée doit être une adresse IP valide, sinon c'est celle de la connexion qui compte.
"""

import ipaddress
import secrets
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings
from starlette.requests import Request

CLIENT_IP_HEADER = "x-client-ip"
INTERNAL_TOKEN_HEADER = "x-internal-token"
UNKNOWN_CLIENT = "unknown"


class ProxySettings(BaseSettings):
    internal_proxy_secret: SecretStr | None = None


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
    peer: str, claimed_ip: str | None, presented_token: str | None, secret: SecretStr | None
) -> str:
    """Le client réel : l'adresse annoncée par le front PHP si le proxy est reconnu."""
    if not claimed_ip or not is_trusted_proxy(presented_token, secret):
        return peer
    try:
        return str(ipaddress.ip_address(claimed_ip.strip()))
    except ValueError:
        return peer


def get_client_ip(request: Request) -> str:
    """Clé des limites (débit, échecs de connexion) : l'adresse du client réel."""
    return client_address_from(
        request.client.host if request.client else UNKNOWN_CLIENT,
        request.headers.get(CLIENT_IP_HEADER),
        request.headers.get(INTERNAL_TOKEN_HEADER),
        proxy_settings().internal_proxy_secret,
    )
