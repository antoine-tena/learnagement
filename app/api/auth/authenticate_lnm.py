from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from api.dependencies import get_user, logger
from auth import login_throttle
from auth.authenticate_tools import create_access_token, revoke_access_token
from core.client_address import get_client_ip
from models.token import Token
from models.user import UserInDB

password_hash = PasswordHash((BcryptHasher(),))


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def __authenticate_user_lnm(user_login: str, password: str) -> UserInDB | None:
    user = get_user(user_login)
    if not user:
        logger.info("auth.lnm_unknown_user")
        return None

    if not verify_password(password, user.password):
        logger.info("auth.lnm_wrong_password", user_id=user.id)
        return None
    return user


async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
) -> Token:
    client_ip = get_client_ip(request)
    login_throttle.check(form_data.username, client_ip)  # 429 avant tout travail

    user = __authenticate_user_lnm(form_data.username, form_data.password)
    if not user:
        login_throttle.register_failure(form_data.username, client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    login_throttle.reset(form_data.username, client_ip)
    access_token = create_access_token(
        data={
            "id": user.id,
            "login": user.mail,
            "email": user.mail,
            "firstname": user.prenom,
            "lastname": user.nom,
            "roles": user.roles,
            "password2update": user.password2update,
        },
    )
    logger.info("auth.lnm_login", user_id=user.id, main_role=user.main_role)
    return Token(access_token=access_token, token_type="bearer")


def logout(token: str | None = None) -> dict[str, str]:
    revoke_access_token(token)
    return {"message": "Logged out"}
