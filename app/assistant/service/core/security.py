"""Authentification : on réutilise le JWT émis par backend_python (POST /token)."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.config import settings

# ai_service n'émet pas de jeton : il vérifie celui de backend_python (POST /token sur le backend).
# Dans Swagger, "Authorize" demande donc simplement de coller ce jeton.
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Jeton obtenu via POST /token sur backend_python (port 44000 en dev)",
)

UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Jeton invalide ou expiré",
    headers={"WWW-Authenticate": "Bearer"},
)


class CurrentUser(dict):
    """Payload du JWT + le jeton brut (pour rappeler l'API principale au nom de l'utilisateur)."""

    @property
    def token(self) -> str:
        return self["_token"]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> CurrentUser:
    if credentials is None:
        raise UNAUTHORIZED
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.INSTANCE_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.InvalidTokenError as err:
        raise UNAUTHORIZED from err
    user = CurrentUser(payload)
    user["_token"] = token
    return user
