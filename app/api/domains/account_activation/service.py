"""Activation d'un compte interne : un lien créé par l'administratif, un mot de passe haché ici.

Les requêtes passent par la connexion de l'appelant, pas par `db_request` : ce dernier
journalise ses paramètres, et l'empreinte du mot de passe n'a rien à faire dans un journal.
"""

from dataclasses import dataclass
from datetime import datetime

import structlog
from sqlalchemy import Connection, text

from auth.authenticate_lnm import password_hash

from .tokens import expiry_from, new_token, token_digest

logger = structlog.get_logger(__name__)

ACCOUNT_TABLES = ("LNM_administratif", "LNM_enseignant", "LNM_etudiant")

_SELECT_INTERN_ACCOUNT_QUERIES = (
    text(
        "SELECT 1 FROM LNM_administratif WHERE LOWER(login) = LOWER(:login) AND intern_account = 1"
    ),
    text("SELECT 1 FROM LNM_enseignant WHERE LOWER(login) = LOWER(:login) AND intern_account = 1"),
    text("SELECT 1 FROM LNM_etudiant WHERE LOWER(login) = LOWER(:login) AND intern_account = 1"),
)

_UPDATE_PASSWORD_QUERIES = (
    text(
        "UPDATE LNM_administratif SET password = :hashed "
        "WHERE LOWER(login) = LOWER(:login) AND intern_account = 1"
    ),
    text(
        "UPDATE LNM_enseignant SET password = :hashed "
        "WHERE LOWER(login) = LOWER(:login) AND intern_account = 1"
    ),
    text(
        "UPDATE LNM_etudiant SET password = :hashed "
        "WHERE LOWER(login) = LOWER(:login) AND intern_account = 1"
    ),
)


@dataclass(frozen=True)
class ActivationToken:
    token: str
    expires_at: datetime


def has_intern_account(conn: Connection, login: str) -> bool:
    """Vrai si un compte interne (hors CAS) porte ce login."""
    for query in _SELECT_INTERN_ACCOUNT_QUERIES:
        if conn.execute(query, {"login": login}).first():
            return True
    return False


def create_activation(
    conn: Connection, login: str, id_administratif: int, now: datetime
) -> ActivationToken | None:
    """Un nouveau lien pour `login`, ou None s'il n'a pas de compte interne."""
    if not has_intern_account(conn, login):
        return None
    token = new_token()
    expires_at = expiry_from(now)
    conn.execute(
        text("""
            INSERT INTO LNM_account_activation
                (token_digest, login, id_administratif, expires_at)
            VALUES (:digest, :login, :id_administratif, :expires_at)
        """),
        {
            "digest": token_digest(token),
            "login": login,
            "id_administratif": id_administratif,
            "expires_at": expires_at.replace(tzinfo=None),
        },
    )
    logger.info("account_activation.created", user_id=id_administratif)
    return ActivationToken(token=token, expires_at=expires_at)


def _consume(conn: Connection, digest: str, now: datetime) -> str | None:
    """Marque le jeton utilisé par une mise à jour conditionnelle ; son login, ou None."""
    params = {"digest": digest, "now": now.replace(tzinfo=None)}
    consumed = conn.execute(
        text("""
            UPDATE LNM_account_activation SET used_at = :now
            WHERE token_digest = :digest AND used_at IS NULL AND expires_at > :now
        """),
        params,
    )
    if consumed.rowcount != 1:
        return None
    login: str = conn.execute(
        text("SELECT login FROM LNM_account_activation WHERE token_digest = :digest"), params
    ).scalar_one()
    return login


def activate(conn: Connection, token: str, password: str, now: datetime) -> bool:
    """Pose le mot de passe du compte lié au jeton ; faux si le jeton est inconnu, usé ou expiré."""
    login = _consume(conn, token_digest(token), now)
    if login is None:
        logger.info("account_activation.refused")
        return False
    hashed = password_hash.hash(password)
    for query in _UPDATE_PASSWORD_QUERIES:
        conn.execute(query, {"hashed": hashed, "login": login})
    logger.info("account_activation.done")
    return True
