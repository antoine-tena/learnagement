"""Logique des laissez-passer et de la validation Traefik `forwardAuth` des projets."""

import os
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import structlog
from fastapi import HTTPException, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import Connection, text

from api.dependencies.user_loader import get_user
from core.projects import get_project, project_name_from_host
from models.user import UserInDB

from .tokens import (
    PROJECT_SESSION_COOKIE,
    create_project_request_token,
    create_project_session_token,
    decode_project_token,
    new_pass_token,
    pass_expiry_from,
    token_digest,
)

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class ProjectPass:
    """Laissez-passer créé pour un utilisateur."""

    token: str
    expires_at: datetime


def create_pass(conn: Connection, project_name: str, user: UserInDB, now: datetime) -> ProjectPass:
    """Crée un laissez-passer de 30 s si le projet existe et autorise le rôle."""
    project = get_project(project_name)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown project")
    if not (set(user.roles) & set(project.roles)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role not allowed")

    token = new_pass_token()
    expires_at = pass_expiry_from(now)
    conn.execute(
        text("""
            INSERT INTO LNM_project_pass (token_digest, project_name, login, expires_at)
            VALUES (:digest, :project_name, :login, :expires_at)
        """),
        {
            "digest": token_digest(token),
            "project_name": project_name,
            # L'identifiant que `get_user` retrouve, pas la clé secondaire
            "login": user.login,
            "expires_at": expires_at.replace(tzinfo=None),
        },
    )
    logger.info("project_pass.created", project=project_name)
    return ProjectPass(token=token, expires_at=expires_at)


def consume_pass(conn: Connection, project_name: str, pass_token: str, now: datetime) -> str | None:
    """Consomme atomiquement un laissez-passer valide ; retourne son login ou `None`."""
    params = {
        "digest": token_digest(pass_token),
        "project_name": project_name,
        "now": now.replace(tzinfo=None),
    }
    consumed = conn.execute(
        text("""
            UPDATE LNM_project_pass SET used_at = :now
            WHERE token_digest = :digest
              AND project_name = :project_name
              AND used_at IS NULL
              AND expires_at > :now
        """),
        params,
    )
    if consumed.rowcount != 1:
        return None
    login: str = conn.execute(
        text("SELECT login FROM LNM_project_pass WHERE token_digest = :digest"),
        {"digest": params["digest"]},
    ).scalar_one()
    return login


def _strip_pass_query(uri: str) -> str:
    split = urlsplit(uri or "/")
    kept = [(k, v) for k, v in parse_qsl(split.query, keep_blank_values=True) if k != "pass"]
    path = split.path or "/"
    return urlunsplit(("", "", path, urlencode(kept), ""))


def _page_url(forwarded_proto: str, forwarded_host: str, forwarded_uri: str) -> str:
    """L'adresse absolue de la page demandée, sans son laissez-passer.

    Absolue : Traefik résout une redirection relative contre l'adresse de l'API, que le
    navigateur ne joint pas.
    """
    scheme = "http" if forwarded_proto.lower() == "http" else "https"
    return f"{scheme}://{forwarded_host}{_strip_pass_query(forwarded_uri)}"


def _extract_pass_token(uri: str) -> str | None:
    split = urlsplit(uri or "/")
    for key, value in parse_qsl(split.query, keep_blank_values=True):
        if key == "pass" and value:
            return value
    return None


def _without_project_session(cookie_header: str) -> str:
    pairs = (pair.strip() for pair in cookie_header.split(";"))
    kept = (pair for pair in pairs if pair.partition("=")[0] != PROJECT_SESSION_COOKIE)
    return "; ".join(pair for pair in kept if pair)


def _require_project_role(login: str, allowed_roles: list[str]) -> UserInDB:
    user = get_user(login)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user")
    if not (set(user.roles) & set(allowed_roles)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role not allowed")
    return user


def authorize_forward_request(
    conn: Connection,
    forwarded_host: str,
    forwarded_uri: str,
    forwarded_proto: str,
    session_cookie: str | None,
    cookie_header: str,
    now: datetime,
) -> Response:
    """Échange un laissez-passer contre un cookie ou délivre un jeton court `X-Project-Token`."""
    project_name = project_name_from_host(forwarded_host)
    project = get_project(project_name) if project_name else None
    if project is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown project")

    pass_token = _extract_pass_token(forwarded_uri)
    if pass_token is not None:
        login = consume_pass(conn, project_name, pass_token, now)
        if login is None:
            logger.info("project_pass.refused", project=project_name)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired pass"
            )
        _require_project_role(login, project.roles)
        session_jwt = create_project_session_token(login, project_name)
        page_url = _page_url(forwarded_proto, forwarded_host, forwarded_uri)
        redirect = RedirectResponse(url=page_url, status_code=302)
        is_secure = forwarded_proto.lower() == "https" or os.getenv("ENV", "dev") == "prod"
        redirect.set_cookie(
            key=PROJECT_SESSION_COOKIE,
            value=session_jwt,
            httponly=True,
            samesite="lax",
            path="/",
            secure=is_secure,
        )
        return redirect

    if not session_cookie:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing project session"
        )
    payload = decode_project_token(session_cookie)
    if payload.get("token_type") != "project_session" or payload.get("project") != project_name:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid project session"
        )
    login_value = payload.get("login")
    if not isinstance(login_value, str) or not login_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid project session"
        )
    user = _require_project_role(login_value, project.roles)
    project_token = create_project_request_token(user.login, user.id, project_name, user.roles)
    headers = {"X-Project-Token": project_token}
    # Traefik remplace l'en-tête Cookie de la requête par celui-ci, ou le retire s'il manque :
    # le projet ne reçoit jamais sa session
    if other_cookies := _without_project_session(cookie_header):
        headers["Cookie"] = other_cookies
    return Response(status_code=status.HTTP_200_OK, headers=headers)
