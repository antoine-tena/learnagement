from api.dependencies.user_loader import get_user
from auth.authenticate_tools import decode_access_token
from models.token import TokenData
from models.user import User
from core.security import oauth2_scheme
from core.logging import logger

from typing import Annotated

from jwt.exceptions import InvalidTokenError

from fastapi import Header, HTTPException, Depends, status


async def get_token_header(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")


async def get_query_token(token: str):
    if token != "jessica":
        raise HTTPException(status_code=400, detail="No Jessica token provided")


# ToDo Utiliser get_user_cached dans get_current_user en interface entre get_current_user et get_user pour avoir un cache Redis et limiter les requesters SQL relative à l'utilisateur
# import redis
# import pickle
#
# redis_client = redis.Redis(host="localhost", port=6379, db=0)
# _CACHE_TTL = 300
#
#
# def get_user_cached(user_login: str, method: str = "byMail") -> UserInDB | None:
#     cache_key = f"user:{method}:{user_login}"
#
#     cached = redis_client.get(cache_key)
#     if cached:
#         return pickle.loads(cached)
#
#     user = get_user(user_login, method)
#     if user:
#         redis_client.setex(cache_key, _CACHE_TTL, pickle.dumps(user))
#     return user

# def invalidate_user_cache(user_login: str):
#     for method in ["byMail", "byLogin"]:
#         redis_client.delete(f"user:{method}:{user_login}")
# # À appeler dans vos endpoints de modification d'utilisateur, logout, voire périodiquement "timeout".

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:

        payload = decode_access_token(token)
        user_login = payload.get("login")

        if user_login is None:
            logger.error(f"Login error with payload: {payload}")
            raise credentials_exception
        token_data = TokenData(login=user_login)

    except InvalidTokenError as e:
        logger.error(f"Invalid token : {e}")
        raise credentials_exception
    user = get_user(token_data.login)
    if user is None:
        logger.error(f"Login error with payload: {payload}")
        raise credentials_exception
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    #if current_user.disabled:
    #    raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


#######################
# Permissions

# def has_role(role_required: str):
#     async def check_role(
#         current_user: Annotated[User, Depends(get_current_user)],
#     ):
#         if role_required not in current_user.roles:
#             logger.error(f"User {current_user.id} has no role {role_required}")
#             raise HTTPException(status_code=403, detail="Unauthorized access")
#
#     return check_role
#
#
# def has_responsabilite(user, type_objet: str, scope: dict) -> bool:
#     """
#     scope = dict de dimensions requises, ex: {"filiere": "IDU", "niveau": "FI4"}
#
#     Logique de subsomption :
#       - type_objet 'all' couvre tout
#       - une dimension absente en BD = wildcard (couvre toutes les valeurs)
#       - une dimension présente en BD doit matcher exactement le scope demandé
#       - une responsabilité avec MOINS de dimensions que le scope est plus large → couvre
#     """
#     for responsability in user.responsabilites:
#
#         # type_objet doit matcher ou être 'all'
#         if responsability["type_objet"] not in (type_objet, "all"):
#             continue
#
#         # Chaque dimension définie en BD doit être satisfaite par le scope
#         # (les dimensions absentes en BD sont des wildcards)
#         match = all(
#             scope.get(dim) == val
#             for dim, val in responsability["dimensions"].items()
#         )
#
#         if match:
#             return True
#
#     return False
