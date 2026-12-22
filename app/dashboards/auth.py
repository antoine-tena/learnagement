import logging
import os
from datetime import timedelta
from functools import lru_cache
from http import HTTPStatus

import jwt
from dash import Dash
from flask import redirect, request, session
from jwt import PyJWKClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(filename)s:%(funcName)s:%(lineno)d - %(message)s",
)

# Cookie posé par le front PHP sur le même hôte : le jeton ne passe pas par l'URL
TOKEN_COOKIE = "lnm_token"
# L'algorithme avec lequel l'API signe ses jetons
JWT_ALGORITHM = "HS256"
# HS256 : au moins 256 bits de clé
MIN_SIGNING_KEY_LENGTH = 32
# Le bloc de la page qui relance les callbacks une fois la session ouverte. Sa valeur n'est lue
# nulle part : la changer dans le navigateur ne fait que rafraîchir.
SESSION_READY_ID = "session_ready"
# La sortie du callback qui ouvre la session
AUTH_BOOTSTRAP_OUTPUT = f"{SESSION_READY_ID}.data"


def token_from_cookie() -> str | None:
    """Le jeton de la requête en cours, ou None s'il n'y en a pas."""
    return request.cookies.get(TOKEN_COOKIE) or None


def _load_signing_key() -> str:
    """La clé de signature de l'API ; sans elle, ou trop courte, l'application ne démarre pas."""
    key = os.getenv("JWT_SIGNING_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "JWT_SIGNING_KEY est absente ou vide : refus de démarrer sans clé de signature."
        )
    if len(key) < MIN_SIGNING_KEY_LENGTH:
        raise RuntimeError(
            f"JWT_SIGNING_KEY trop courte ({MIN_SIGNING_KEY_LENGTH} caractères minimum)."
        )
    return key


# Échoue à l'import, donc au démarrage de l'application
SECRET_KEY = _load_signing_key()


def is_token_valid(token, leeway=30) -> bool:
    """Vrai si le jeton est signé par l'API et non expiré."""
    try:
        decode_token(token, leeway)
        return True
    except jwt.InvalidTokenError:
        return False


def _is_oidc_enabled() -> bool:
    return os.getenv("OIDC_ENABLED", "false").strip().lower() in ("1", "true", "yes", "on")


def _oidc_issuer() -> str:
    return os.getenv("OIDC_ISSUER", "").strip().rstrip("/")


def _oidc_jwks_url() -> str:
    base = os.getenv("OIDC_INTERNAL_URL", "").strip().rstrip("/") or _oidc_issuer()
    if not base:
        raise jwt.InvalidTokenError("OIDC_ISSUER absent")
    return f"{base}/protocol/openid-connect/certs"


@lru_cache(maxsize=4)
def _jwk_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def _decode_oidc_token(token: str, leeway: int) -> dict:
    signing_key = _jwk_client(_oidc_jwks_url()).get_signing_key_from_jwt(token)
    audience = os.getenv("OIDC_CLIENT_ID") or None
    issuer = _oidc_issuer() or None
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
        leeway=timedelta(seconds=leeway),
    )


def decode_token(token, leeway=30) -> dict:
    """Décode et vérifie le jeton : signature, algorithme fermé, expiration obligatoire.

    Accepte le jeton HS256 signé par l'API ou, quand OIDC_ENABLED=true, un jeton RS256 OIDC.
    Lève jwt.InvalidTokenError si le jeton est absent, forgé ou expiré.
    """
    if not token:
        raise jwt.InvalidTokenError("aucun jeton")
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") == "RS256" and _is_oidc_enabled():
            payload = _decode_oidc_token(token, leeway)
        else:
            payload = jwt.decode(
                token,
                key=SECRET_KEY,
                algorithms=[JWT_ALGORITHM],
                options={"verify_signature": True, "verify_exp": True, "require": ["exp"]},
                leeway=timedelta(seconds=leeway),
            )
    except jwt.ExpiredSignatureError:
        logging.warning("Jeton expiré")
        raise
    except jwt.InvalidTokenError:
        logging.warning("Jeton invalide")
        raise
    logging.info("Token valide pour user_id=%s", payload.get("id") or payload.get("sub"))
    return payload


def callback_outputs(output: str) -> set[str]:
    """Les sorties d'un callback Dash, depuis le champ "output" de la requête.

    Une sortie : "id.prop" ; plusieurs : "..id1.prop1...id2.prop2..". Le suffixe "@hash"
    des sorties allow_duplicate est retiré.
    """
    if not isinstance(output, str) or not output:
        return set()
    if output.startswith("..") and output.endswith(".."):
        parts = output[2:-2].split("...")
    else:
        parts = [output]
    return {part.split("@", 1)[0] for part in parts}


class FlaskAuth(Dash):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Intercepter toutes les requêtes de callback
        @self.server.before_request
        def check_authentication():
            from flask import request

            # Vérifier si c'est un callback Dash. `endswith` : Dash peut être servi sous un
            # préfixe, la barrière doit le suivre
            if request.path.endswith("/_dash-update-component"):
                data = request.get_json(silent=True) or {}

                # Le callback qui ouvre la session (render_page) est exempté : il valide le cookie
                # lui-même, et sans jeton répond le lien de reconnexion. Il a plusieurs sorties :
                # on teste l'appartenance, pas une sous-chaîne.
                if AUTH_BOOTSTRAP_OUTPUT in callback_outputs(data.get("output", "")):
                    return

                # Le cookie lnm_token fait foi, pas la session Flask : la déconnexion PHP l'efface,
                # et les callbacks sont alors refusés.
                if not is_token_valid(token_from_cookie()):
                    session.pop("token", None)
                    # 204 : Dash n'actualise rien, sans erreur affichée. Au premier chargement,
                    # la barre latérale part avant le callback qui ouvre la session, puis repart.
                    logging.info("Callback refusé : jeton de session absent ou invalide")
                    return "", HTTPStatus.NO_CONTENT

        @self.server.route("/logout")
        def dash_logout():
            session.pop("token", None)
            front_url = os.getenv("FRONT_PHP_URL", "").strip().rstrip("/")
            if front_url:
                target = f"{front_url}/logout"
            elif _is_oidc_enabled() and _oidc_issuer():
                target = f"{_oidc_issuer()}/protocol/openid-connect/logout"
            else:
                target = "/"
            response = redirect(target)
            response.delete_cookie(TOKEN_COOKIE, path="/")
            return response
