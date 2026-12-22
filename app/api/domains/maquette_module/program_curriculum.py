"""La maquette d'une filière : ses modules avec leur UE, leur statut, leur année et leurs heures."""

from typing import Annotated

from fastapi import APIRouter, Depends

from access_control.predicates import is_current_user_filiere_responsible
from api.dependencies import Rows, get_current_active_user
from models.request import SQLRequest
from models.user import User

from ._db import db_request

router = APIRouter()

STUDY_MANAGER_ROLE = "responsable_etudes"


@router.get(
    "/filieres/{nom_filiere}/maquette",
    tags=["module", "filiere"],
    summary="Maquette d'une filière",
    description="Modules de la maquette d'une filière, avec leur UE, statut, année et volumes "
    "horaires (une ligne par module et par UE/promo). Réservé au rôle "
    "« responsable_etudes » et aux responsables de la filière "
    "(responsabilité « filiere » couvrant cette filière).",
    response_model=None,
)
def get_maquette_filiere(
    nom_filiere: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = SQLRequest(
        request="""
            SELECT
                LNM_filiere.nom_filiere AS "filiere",
                LNM_statut.nom_statut AS "statut",
                LNM_promo.annee,
                LNM_promo.site,
                LNM_promo.parcour,
                MAQUETTE_learning_unit.learning_unit_code AS "ue_code",
                MAQUETTE_learning_unit.learning_unit_name AS "ue_nom",
                MAQUETTE_module.id_module,
                MAQUETTE_module.code_module,
                MAQUETTE_module.nom AS "nom_module",
                MAQUETTE_module.id_semestre,
                MAQUETTE_module."hCM",
                MAQUETTE_module."hTD",
                MAQUETTE_module."hTP"
            FROM MAQUETTE_module
                JOIN MAQUETTE_module_as_learning_unit
                  ON MAQUETTE_module_as_learning_unit.id_module = MAQUETTE_module.id_module
                JOIN MAQUETTE_learning_unit
                  ON MAQUETTE_learning_unit.id_learning_unit
                      = MAQUETTE_module_as_learning_unit.id_learning_unit
                JOIN LNM_promo ON LNM_promo.id_promo = MAQUETTE_learning_unit.id_promo
                JOIN LNM_filiere ON LNM_filiere.id_filiere = LNM_promo.id_filiere
                LEFT JOIN LNM_statut ON LNM_statut.id_statut = LNM_promo.id_statut
            WHERE LOWER(LNM_filiere.nom_filiere) = LOWER(%(nom_filiere)s)
            ORDER BY statut, LNM_promo.annee, ue_code, MAQUETTE_module.code_module
        """,
        # Lu par le prédicat : le périmètre est celui de la requête SQL.
        params={"nom_filiere": nom_filiere},
        allowedRolesRequester={
            "roles": [STUDY_MANAGER_ROLE],
            "predicate": is_current_user_filiere_responsible,
        },
    )
    return db_request(current_user, request)
