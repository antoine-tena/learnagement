"""Routes FastAPI de vérification de cohérence des données."""

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends

from api.dependencies import Rows, db_request, get_current_active_user
from models.request import SQLRequest
from models.user import User

from .requests_base import BASE_REQUESTS
from .requests_sequencage import SEQUENCAGE_REQUESTS

logger = structlog.get_logger(__name__)

router = APIRouter()

requests = BASE_REQUESTS | SEQUENCAGE_REQUESTS


def run_check(current_user: User, query_name: str) -> Rows:
    return db_request(current_user, SQLRequest(**requests[query_name]))


##################
# Enseignant
##################
@router.get(
    "/enseignant_sans_cours",
    tags=["check"],
    summary="Teacher without session",
    description="Check teacher without session.",
    response_model=None,
)
def check_lnm_enseignant_sans_cours(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_checkLNM_enseignant_sans_cours")


#########################
# Module
#########################
@router.get(
    "/module_sans_unite_d_enseignement",
    tags=["check"],
    summary="Module without learning unit",
    description="Check module not link to a learning unit.",
    response_model=None,
)
def check_maquette_module_without_learning_unit(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_checkMAQUETTE_moduleWithoutLearningUnit")


@router.get(
    "/module_sans_apprentissage_critique",
    tags=["check"],
    summary="Module without apprentissage critique",
    description="Check module without apprentissage critique.",
    response_model=None,
)
def module_sans_apprentissage_critique(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_module_sans_apprentissage_critique")


@router.get(
    "/module_detail_ects",
    tags=["check"],
    summary="ECTs weight",
    description="Check ratio hours ECTs.",
    response_model=None,
)
def module_detail_ects(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_module_detail_ects")


########################
# Class
########################


@router.get(
    "/session_sans_intervenant",
    tags=["check"],
    summary="Session without teacher",
    description="Check session without teacher.",
    response_model=None,
)
def session_sans_intervenant(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_session_sans_intervenant")


@router.get(
    "/session_reference_corruption",
    tags=["check"],
    summary="Session foreign K coruption",
    description="Check session not linked to module.",
    response_model=None,
)
def session_reference_corruption(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_session_reference_corruption")


@router.get(
    "/person_id_duplicates",
    tags=["check"],
    summary="Duplicate person IDs",
    description="Check person IDs present in more than one people table.",
    response_model=None,
)
def person_id_duplicates(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_person_id_duplicates")


# ToDo to finished
@router.get(
    "/maquette_vs_sequencage",
    tags=["check"],
    summary="Session hours Vs Program",
    description="Check whether the number of sequencage hours corresponds to the program.",
    response_model=None,
)
def maquette_vs_sequencage(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    return run_check(current_user, "get_maquette_vs_sequencage")


@router.get(
    "/maquette_vs_sequencage/{id_responsable}",
    tags=["check"],
    summary="Session hours Vs Program",
    description="Check whether the number of sequencage hours corresponds to the program.",
    response_model=None,
)
def maquette_vs_sequencage_by_id_resp(
    id_responsable: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    # La requête déclarée est partagée : ses paramètres et sa règle se résolvent dans une copie
    declared = requests["get_maquette_vs_sequencage_by_idResp"]
    resolved = SQLRequest(
        request=declared["request"],
        params=declared["params"](id_responsable),
        allowedRolesRequester=declared["allowedRolesRequester"],
    )
    return db_request(current_user, resolved)
