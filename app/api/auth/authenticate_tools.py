import os
import uuid
from datetime import UTC, datetime, timedelta

import dotenv
import jwt
from fastapi import HTTPException, status

from core.oidc import decode_oidc_token, is_oidc_enabled
from repositories.revoked_tokens import is_token_revoked, revoke_token

dotenv.load_dotenv(".env")

JWT_SIGNING_KEY = os.getenv("JWT_SIGNING_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = int(os.getenv("SESSION_TIMEOUT"))


# def authenticate_user(user_login: str, password: str, method: str = "byMail"):
#     if method == "LNM":
#         user = get_user(user_login, method=method)
#         if not user:
#             logger.info(f"User {user_login} does not exist")
#             return False
#
#         if not verify_password(password, user.password):
#             logger.info(f"User {user_login} password does not match")
#             return False
#     elif method == "LDAP":
#         is_ldap_user = validate_ldap(user_login, password)
#         if not is_ldap_user:
#             logger.info(f"Incorect LDAP user or password")
#             return False
#         user = get_user_from_ldap(user_login)
#     return user


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if not expires_delta:
        expires_delta = timedelta(seconds=ACCESS_TOKEN_EXPIRE_SECONDS)
    expire = datetime.now(UTC) + expires_delta

    to_encode.update({"exp": expire, "jti": str(to_encode.get("jti") or uuid.uuid4())})
    encoded_jwt = jwt.encode(to_encode, JWT_SIGNING_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def _decode_raw_token(token: str) -> dict:
    """Décode et vérifie la signature/expiration d'un JWT (HS256 local ou RS256 OIDC)."""
    header = jwt.get_unverified_header(token)
    if header.get("alg") != ALGORITHM and is_oidc_enabled():
        audience = os.getenv("OIDC_CLIENT_ID") or None
        return decode_oidc_token(token, audience=audience)
    return jwt.decode(token, JWT_SIGNING_KEY, algorithms=[ALGORITHM])


def decode_access_token(token: str) -> dict:
    """Décode, valide et vérifie la non-révocation d'un JWT. Lève HTTPException(401) si invalide."""
    try:
        payload = _decode_raw_token(token)
    except jwt.PyJWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from e
    jti = payload.get("jti")
    if isinstance(jti, str) and jti and is_token_revoked(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )
    return payload


def revoke_access_token(token: str | None) -> None:
    """Révoque un jeton JWT jusqu'à son expiration s'il porte un `jti`."""
    if not token:
        return
    try:
        payload = _decode_raw_token(token)
    except jwt.PyJWTError:
        return
    jti = payload.get("jti")
    exp = payload.get("exp")
    if isinstance(jti, str) and jti and isinstance(exp, (int, float)):
        revoke_token(jti, datetime.fromtimestamp(exp, tz=UTC))
