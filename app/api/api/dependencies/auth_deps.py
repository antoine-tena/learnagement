"""Dépendances FastAPI d'authentification et d'extraction de l'utilisateur courant."""

from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from jwt.exceptions import InvalidTokenError

from auth.authenticate_tools import decode_access_token
from auth.service_token import (
    is_readonly_service_route_allowed,
    is_valid_readonly_service_token,
    make_readonly_service_user,
)
from core.logging import logger
from core.projects import allows_route, get_project, is_call_from
from core.security import oauth2_scheme
from models.token import TokenData
from models.user import User, UserInDB

from .user_loader import get_user


async def _enforce_project_scope(request: Request, payload: dict[str, Any], user: UserInDB) -> None:
    """Vérifie qu'un jeton de projet correspond au projet appelant, aux rôles et à la fiche."""
    project_name = payload.get("project")
    if not isinstance(project_name, str) or not project_name:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid project token"
        )

    caller_project = request.headers.get("X-Project-Name")
    if caller_project is not None and caller_project != project_name:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Project token does not match caller project",
        )

    project = get_project(project_name)
    if project is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown project")

    # L'en-tête ci-dessus est déclaré par le projet ; son adresse réseau ne se choisit pas
    if not await is_call_from(request.client.host if request.client else None, project):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Project token does not match caller project",
        )

    if not (set(user.roles) & set(project.roles)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role not allowed")

    route = request.scope.get("route")
    route_path = getattr(route, "path", None) or request.url.path
    if not allows_route(project, request.method, route_path):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Route not declared in project manifest",
        )


async def get_current_user(
    request: Request,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> UserInDB:
    if is_valid_readonly_service_token(token):
        route = request.scope.get("route")
        route_path: str | None = getattr(route, "path", None)
        if not is_readonly_service_route_allowed(request.method, route_path):
            logger.warning(
                "auth.service_token_forbidden",
                method=request.method,
                route=route_path,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Service token is restricted to read-only maquette and module routes",
            )
        return make_readonly_service_user()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_login = (
            payload.get("login") or payload.get("preferred_username") or payload.get("email")
        )
        if user_login is None:
            logger.error("auth.token_without_login")
            raise credentials_exception
        token_data = TokenData(login=user_login)
    except InvalidTokenError as e:
        logger.error("auth.invalid_token", error=str(e))
        raise credentials_exception from e
    # Le cookie d'un projet n'ouvre que son adresse, jamais l'API
    if payload.get("token_type") == "project_session":
        raise credentials_exception
    user = get_user(token_data.login)
    if user is None:
        logger.error("auth.token_unknown_user")
        raise credentials_exception
    if payload.get("token_type") == "project":
        await _enforce_project_scope(request, payload, user)
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user
