import logging
import os
from http import HTTPStatus
import jwt
from datetime import datetime, timezone, timedelta

from functools import wraps

from flask import redirect, request, session, jsonify
from dash import Dash, Input, Output, State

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
# La sortie du callback qui pose le jeton de la session
AUTH_BOOTSTRAP_OUTPUT = "token.data"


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


def decode_token(token, leeway=30) -> dict:
    """Décode et vérifie le jeton : signature, algorithme fermé, expiration obligatoire.

    Lève jwt.InvalidTokenError si le jeton est absent, forgé ou expiré.
    """
    if not token:
        raise jwt.InvalidTokenError("aucun jeton")
    try:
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
    logging.info("Token valide pour user_id=%s", payload.get("id"))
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

                # Le callback qui écrit dans 'token' (render_page) est exempté : c'est lui qui pose
                # session["token"] depuis le cookie, qu'il valide lui-même. Il a plusieurs sorties :
                # on teste l'appartenance, pas une sous-chaîne.
                if AUTH_BOOTSTRAP_OUTPUT in callback_outputs(data.get("output", "")):
                    return

                token = session.get("token")

                if not is_token_valid(token):
                    session.pop("token", None)
                    # 204 : Dash n'actualise rien, sans erreur affichée. Au premier chargement,
                    # la barre latérale part avant le callback qui pose le jeton, puis repart.
                    logging.info("Callback refusé : jeton de session absent ou invalide")
                    return "", HTTPStatus.NO_CONTENT
