"""Traefik : le mode de l'instance, ses réglages vérifiés, et l'adresse du réseau des fronts."""

import ipaddress
import logging

from launcher.config import NC, PROD_ENV, YELLOW

logger = logging.getLogger(__name__)

type Variables = dict[str, str]

MODE_NONE = "none"
MODE_LOCAL = "local"
MODE_DOMAIN = "domain"
MODES = (MODE_NONE, MODE_LOCAL, MODE_DOMAIN)
SERVICES = ("socket_proxy", "traefik")
LOCAL_HOSTS = ("", "localhost")
LOCAL_SUFFIX = ".localhost"
DEFAULT_FRONT_SUBNET = "172.28.0.0/24"
DEFAULT_FRONT_IP = "172.28.0.2"


def default_mode(env: str) -> str:
    """Sans Traefik en dev ; en prod, Traefik avec l'autorité locale."""
    return MODE_LOCAL if env == PROD_ENV else MODE_NONE


def resolve_mode(variables: Variables, containers: list[str], warn: bool = False) -> str:
    """Le mode réellement appliqué : `none` quand les services de Traefik manquent de la liste."""
    mode = (variables.get("TRAEFIK_MODE") or default_mode(variables["ENV"])).strip().lower()
    if mode not in MODES:
        raise ValueError(f"TRAEFIK_MODE='{mode}' invalide, valeurs possibles : {MODES}")
    if mode != MODE_NONE and not set(SERVICES) <= set(containers):
        logger.warning(
            "%sTRAEFIK_MODE=%s mais Traefik est absent des conteneurs : none%s", YELLOW, mode, NC
        )
        return MODE_NONE
    return mode


def uses_local_tls(variables: Variables, containers: list[str]) -> bool:
    """Dit si Traefik sert le certificat local (mode `local`, ou `domain` sans Let's Encrypt)."""
    mode = resolve_mode(variables, containers)
    if mode == MODE_LOCAL:
        return True
    if mode == MODE_DOMAIN:
        return variables.get("TRAEFIK_LOCAL_TLS", "").strip().lower() in ("1", "true", "yes", "on")
    return False


def front_network(variables: Variables) -> tuple[ipaddress.IPv4Network, ipaddress.IPv4Address]:
    """Le réseau des fronts et l'adresse fixe de Traefik, qui doit être dans sa moitié basse."""
    try:
        subnet = ipaddress.IPv4Network(variables.get("FRONT_SUBNET") or DEFAULT_FRONT_SUBNET)
        address = ipaddress.IPv4Address(variables.get("TRAEFIK_FRONT_IP") or DEFAULT_FRONT_IP)
    except ValueError as error:
        raise ValueError(f"FRONT_SUBNET / TRAEFIK_FRONT_IP invalides : {error}") from error
    lower_half, _ = subnet.subnets(prefixlen_diff=1)
    if address not in lower_half:
        raise ValueError(
            f"TRAEFIK_FRONT_IP={address} doit être dans la moitié basse de {subnet} "
            f"({lower_half}) : les autres conteneurs prennent la moitié haute"
        )
    return subnet, address


def front_ip_range(variables: Variables) -> str:
    """La moitié haute du réseau des fronts, donnée aux conteneurs autres que Traefik."""
    subnet, _ = front_network(variables)
    return str(list(subnet.subnets(prefixlen_diff=1))[1])


def validate(variables: Variables, containers: list[str], mode: str) -> None:
    """Refuse un réglage de Traefik qui laisserait la production sans certificat."""
    if mode == MODE_NONE:
        return
    domain = variables.get("DOMAIN", "")
    if mode == MODE_DOMAIN:
        if domain in LOCAL_HOSTS or domain.endswith(LOCAL_SUFFIX):
            raise ValueError("TRAEFIK_MODE=domain nécessite un vrai DOMAIN (pas localhost)")
        if not variables.get("ACME_EMAIL"):
            raise ValueError("TRAEFIK_MODE=domain nécessite ACME_EMAIL")
    front_network(variables)
