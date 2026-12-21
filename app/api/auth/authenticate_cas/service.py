import os
import hmac

from fastapi import HTTPException, status, Header
from typing import Annotated, Optional

from models.token import Token
from api.dependencies import logger, get_user
from auth.authenticate_tools import create_access_token
from auth.authenticate_cas.schemas import CasUserProvision
from auth.authenticate_cas.provisioning import (
    _determine_role_from_cas_groups,
    _create_cas_user,
)


# --- Vérification du token de service CAS ---
def verify_cas_service_token(x_cas_token: Annotated[Optional[str], Header()] = None):
    expected = os.getenv("CAS_SERVICE_TOKEN")

    if not expected:
        # Config cassée : on refuse tout, on ne loggue pas la valeur
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CAS service token not configured",
        )
    if not x_cas_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing CAS service token",
        )

    # Comparaison à temps constant
    try:
        # encode() force bytes → lève TypeError si non-ASCII (désiré)
        if not hmac.compare_digest(x_cas_token.encode("utf-8"), expected.encode("utf-8")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid CAS service token",
            )
    except TypeError:
        # Caractères non-ASCII → token invalide par construction
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid CAS service token",
        )

async def authenticate_cas(data: CasUserProvision) -> Token:
    """
    Point d'entrée unique pour l'auth CAS.
    Cherche l'user, le crée si premier login, retourne toujours un JWT.
    """
    user = get_user(data.login)
    main_role = ""
    if not user:

        logger.info(f"Premier login CAS pour '{data.login}', provisionnement...")

        # Détermination du rôle depuis les groupes CAS
        main_role = _determine_role_from_cas_groups(data.members)

        if main_role is None:
            logger.error(f"Aucun groupe autorisé pour '{data.login}' : {data.members}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez pas accès à cette application"
            )

        user = _create_cas_user(data, main_role=main_role)

    if not user:
        logger.error(f"Échec provisionnement CAS pour '{data.login}' avec le rôle principal '{main_role}'")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CAS authentication failed"
        )

    access_token = create_access_token(
        data={"id": user.id,
              "login": user.login,
              "email": user.mail,
              "firstname": user.prenom,
              "lastname": user.nom,
              "roles": user.roles,
              "password2update": False
              },
    )

    logger.info(f"CAS user {user.mail} connected with roles {user.roles}")

    return Token(access_token=access_token, token_type="bearer")
