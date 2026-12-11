# import auth.authenticate_ldap
import os
from collections.abc import Callable
from typing import Annotated

import dotenv
import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

import auth.authenticate_cas as authenticate_cas
import auth.authenticate_lnm as authenticate_lnm
from api.dependencies import get_user, logger
from auth.authenticate_tools import create_access_token
from core.oidc import decode_oidc_token, is_oidc_enabled
from core.rate_limit import LOGIN_RATE_LIMIT, limiter
from core.security import oauth2_scheme_optional
from models.token import Token

dotenv.load_dotenv(".env")

# SECRET_KEY = os.getenv("INSTANCE_SECRET")
# ALGORITHM = "HS256"
# ACCESS_TOKEN_EXPIRE_SECONDS = int(os.getenv("SESSION_TIMEOUT"))

router = APIRouter()


@router.post(
    "/token", tags=["Auth"], summary="Token", description="Authenticate user and return JWT token"
)
@limiter.limit(LOGIN_RATE_LIMIT)
async def login_for_access_token(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    return await authenticate_lnm.login_for_access_token(form_data, request)


# ToDo refactor so that CAS data is CasTicket and endpoint validate the ticket
@router.post(
    "/token-cas",
    tags=["Auth"],
    summary="CAS login or provision",
    description="Internal endpoint — login or create user from CAS, returns JWT token",
)
async def cas_login(
    data: authenticate_cas.CasUserProvision, x_cas_token: Annotated[str | None, Header()] = None
) -> Token:
    # logger.info(f"CAS login {data}")
    authenticate_cas.verify_cas_service_token(x_cas_token)
    return await authenticate_cas.authenticate_cas(data)


class OidcTokenExchange(BaseModel):
    id_token: str


@router.post(
    "/token-oidc",
    tags=["Auth"],
    summary="OIDC token exchange",
    description="Validate an OIDC ID token and issue a Learnagement session JWT with DB roles",
)
async def oidc_login(data: OidcTokenExchange) -> Token:
    if not is_oidc_enabled():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="OIDC authentication is disabled",
        )
    audience = os.getenv("OIDC_CLIENT_ID") or None
    try:
        claims = decode_oidc_token(data.id_token, audience=audience)
    except jwt.PyJWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid OIDC token",
        ) from e

    login = claims.get("preferred_username") or claims.get("email")
    if not isinstance(login, str) or not login:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OIDC token missing user identifier",
        )

    user = get_user(login)
    if not user:
        members = claims.get("groups") or claims.get("members") or []
        if isinstance(members, list) and members:
            cas_data = authenticate_cas.CasUserProvision(
                login=login,
                email=str(claims.get("email") or ""),
                nom=str(claims.get("family_name") or ""),
                prenom=str(claims.get("given_name") or ""),
                members=[str(m) for m in members],
            )
            return await authenticate_cas.authenticate_cas(cas_data)
        logger.warning("auth.oidc_unknown_user", login=login)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'avez pas accès à cette application",
        )

    access_token = create_access_token(
        data={
            "id": user.id,
            "login": user.login,
            "email": user.mail,
            "firstname": user.prenom,
            "lastname": user.nom,
            "roles": user.roles,
            "password2update": False,
        },
    )
    logger.info("auth.oidc_login", user_id=user.id, main_role=user.main_role)
    return Token(access_token=access_token, token_type="bearer")


@router.post(
    "/logout",
    tags=["Auth"],
    summary="User logout",
    description="Revoke JWT token",
    response_model=None,
)
def logout(token: Annotated[str | None, Depends(oauth2_scheme_optional)] = None) -> object:
    return authenticate_lnm.logout(token)


# ToDo check usefully => comment or remove
def permission[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return func(*args, **kwargs)

    return wrapper


# ToDo check usefully => comment or remove
def main() -> dict[str, str]:
    return {"message": "authenticate module"}


# ToDo check usefully => comment or remove
if __name__ == "__main__":
    main()
