"""Jetons des projets : laissez-passer 30 s, cookie de session projet, jeton court."""

import hashlib
import secrets
from datetime import datetime, timedelta

from auth.authenticate_tools import create_access_token, decode_access_token

PASS_BYTES = 32
PASS_LIFETIME = timedelta(seconds=30)
PROJECT_SESSION_LIFETIME = timedelta(hours=8)
PROJECT_TOKEN_LIFETIME = timedelta(seconds=60)
PROJECT_SESSION_COOKIE = "lnm_project_session"


def new_pass_token() -> str:
    """Un laissez-passer imprévisible, sûr dans une URL."""
    return secrets.token_urlsafe(PASS_BYTES)


def token_digest(token: str) -> str:
    """L'empreinte SHA-256 du laissez-passer, seule forme gardée en base."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def pass_expiry_from(now: datetime) -> datetime:
    """Fin de validité d'un laissez-passer (30 s)."""
    return now + PASS_LIFETIME


def create_project_session_token(login: str, project_name: str) -> str:
    """Jeton de session propre à l'adresse d'un projet."""
    return create_access_token(
        data={"login": login, "project": project_name, "token_type": "project_session"},
        expires_delta=PROJECT_SESSION_LIFETIME,
    )


def create_project_request_token(
    login: str, user_id: int, project_name: str, roles: list[str]
) -> str:
    """Jeton court transmis au projet dans `X-Project-Token`, jamais la session."""
    return create_access_token(
        data={
            "login": login,
            "id": user_id,
            "project": project_name,
            "roles": roles,
            "token_type": "project",
        },
        expires_delta=PROJECT_TOKEN_LIFETIME,
    )


def decode_project_token(token: str) -> dict[str, object]:
    """Décode un jeton de session ou de requête projet."""
    return decode_access_token(token)
