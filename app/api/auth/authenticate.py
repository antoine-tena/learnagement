# import auth.authenticate_ldap
from collections.abc import Callable
from typing import Annotated

import dotenv
from fastapi import APIRouter, Depends, Header, Request
from fastapi.security import OAuth2PasswordRequestForm

import auth.authenticate_cas as authenticate_cas
import auth.authenticate_lnm as authenticate_lnm
from core.rate_limit import LOGIN_RATE_LIMIT, limiter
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


@router.post(
    "/logout", tags=["Auth"], summary="User logout", description="...", response_model=None
)
def logout() -> object:
    return authenticate_lnm.logout()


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
