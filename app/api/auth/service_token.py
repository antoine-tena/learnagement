"""Jeton de service en lecture seule pour l'accès externe aux maquettes et modules."""

import hmac
import os

from models.user import SERVICE_READONLY_ROLE, UserInDB

READONLY_SERVICE_TOKEN_ENV = "READONLY_SERVICE_TOKEN"

# Contrat stable : seules ces routes GET (maquettes et modules) sont accessibles au jeton de
# service. Toute autre route ou méthode d'écriture reçoit 403 Forbidden.
READONLY_SERVICE_ALLOWED_ROUTES: frozenset[str] = frozenset(
    {
        "/m2c3",
        "/modules/responsables",
        "/modules/responsables/{id_responsable}",
        "/modules/etudiants/{id_etudiant}",
        "/disciplines",
        "/module/{id_module}/apc",
        "/filieres/{nom_filiere}/maquette",
        "/modules/intervenants",
        "/modules/intervenants/{id_intervenant}",
        "/modules/sequencages/{id_responsable}",
        "/modules/sequences/{id_responsable}",
        "/modules/sessions/{id_responsable}",
        "/modules/{id_module}/dependencies",
        "/modules/{id_module}/sequence_dependencies",
        "/modules/gantt/{id_responsable}",
        "/modules/gantt/etudiant/{id_etudiant}",
    }
)


def is_valid_readonly_service_token(presented_token: str) -> bool:
    """Vérifie en temps constant si le jeton présenté correspond à READONLY_SERVICE_TOKEN."""
    expected = os.getenv(READONLY_SERVICE_TOKEN_ENV, "")
    if not expected or not presented_token:
        return False
    return hmac.compare_digest(presented_token.encode("utf-8"), expected.encode("utf-8"))


def is_readonly_service_route_allowed(method: str, route_path: str | None) -> bool:
    """Autorise uniquement GET sur les routes de maquettes et de modules."""
    if method.upper() != "GET" or route_path is None:
        return False
    return route_path in READONLY_SERVICE_ALLOWED_ROUTES


def make_readonly_service_user() -> UserInDB:
    """Construit l'identité technique associée au jeton de service en lecture seule."""
    return UserInDB(
        id=0,
        login="service:readonly",
        prenom="Service",
        nom="Readonly",
        mail=None,
        ExplicitSecondaryK="service:readonly",
        main_role=SERVICE_READONLY_ROLE,
        roles=["connected_user", SERVICE_READONLY_ROLE],
        responsibilities=[],
        password2update=False,
        password=None,
    )
