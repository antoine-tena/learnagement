"""Validation des jetons OpenID Connect (Keycloak) via JWKS."""

import os
from functools import lru_cache
from typing import Any

import jwt
from jwt import PyJWKClient


def is_oidc_enabled() -> bool:
    """Vrai lorsque l'authentification OpenID Connect est activée."""
    return os.getenv("OIDC_ENABLED", "false").strip().lower() in ("1", "true", "yes", "on")


def oidc_issuer() -> str:
    return os.getenv("OIDC_ISSUER", "").strip().rstrip("/")


def oidc_jwks_url() -> str:
    """URL interne (conteneur -> conteneur) du jeu de clés publiques JWKS."""
    base = os.getenv("OIDC_INTERNAL_URL", "").strip().rstrip("/") or oidc_issuer()
    if not base:
        raise RuntimeError("OIDC_ISSUER ou OIDC_INTERNAL_URL requis quand OIDC_ENABLED=true")
    return f"{base}/protocol/openid-connect/certs"


@lru_cache(maxsize=4)
def _jwk_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def decode_oidc_token(token: str, audience: str | None = None) -> dict[str, Any]:
    """Décode et vérifie un JWT OIDC signé en RS256 par Keycloak."""
    jwks_url = oidc_jwks_url()
    signing_key = _jwk_client(jwks_url).get_signing_key_from_jwt(token)
    issuer = oidc_issuer() or None
    return jwt.decode(
        token,
        key=signing_key.key,
        algorithms=["RS256"],
        audience=audience,
        issuer=issuer,
        options={
            "verify_signature": True,
            "verify_exp": True,
            "require": ["exp"],
            "verify_aud": bool(audience),
        },
    )
