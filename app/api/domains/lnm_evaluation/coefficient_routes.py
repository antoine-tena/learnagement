"""Routes de saisie des coefficients : d'une évaluation, et d'un module dans une UE."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from access_control.rules import get_route_rule
from api.dependencies import Rows, get_current_active_user
from models.coefficient import AssessmentCoefficientUpdate, ModuleCoefficientUpdate
from models.request import SQLRequest
from models.user import User

from . import coefficient_queries as queries
from ._db import db_request, get_connection

router = APIRouter()

TEACHER_ASSESSMENTS_PATH = "/evaluations/classical/enseignants/{id_enseignant}/assessments"
MODULE_COEFFICIENTS_PATH = "/learning-units/module-coefficients"
ASSESSMENT_COEFFICIENT_PATH = "/modules/{id_module}/assessments/coefficient"
MODULE_COEFFICIENT_PATH = "/modules/{id_module}/learning-units/{id_learning_unit}/coefficient"


def _replace_coefficient(
    user: User,
    rule: object,
    target: queries.CoefficientTarget,
    coefficient: object,
    params: dict[str, Any],
) -> None:
    """Remplace le coefficient (ou le retire) en une transaction ; 404 si la cible n'existe pas."""

    def run(sql: str) -> Rows:
        request = SQLRequest(request=sql, params=params, allowedRolesRequester=rule)
        return db_request(user, request, conn=conn)

    with get_connection() as conn:
        if not run(target.exists_sql):
            raise HTTPException(status_code=404, detail=target.missing_message)
        run(target.delete_sql)
        if coefficient is not None:
            run(target.insert_sql)


@router.get(
    TEACHER_ASSESSMENTS_PATH,
    tags=["enseignant"],
    summary="Assessments of my modules",
    description="Assessments of the modules of a teacher, with their coefficient",
    response_model=None,
)
def get_classical_enseignant_assessments(
    id_enseignant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = SQLRequest(
        request=queries.TEACHER_ASSESSMENTS_SQL,
        params={"id_enseignant": id_enseignant},
        allowedRolesRequester=get_route_rule("GET", TEACHER_ASSESSMENTS_PATH),
    )
    return db_request(current_user, request)


@router.get(
    MODULE_COEFFICIENTS_PATH,
    tags=["module"],
    summary="Module coefficients",
    description="Coefficient of each module in each learning unit",
    response_model=None,
)
def get_module_coefficients(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = SQLRequest(
        request=queries.MODULE_COEFFICIENTS_SQL,
        allowedRolesRequester=get_route_rule("GET", MODULE_COEFFICIENTS_PATH),
    )
    return db_request(current_user, request)


@router.patch(
    ASSESSMENT_COEFFICIENT_PATH,
    tags=["module"],
    summary="Set an assessment coefficient",
    description="Coefficient of an assessment in its module; null removes it",
    response_model=None,
)
def set_assessment_coefficient(
    id_module: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    update: AssessmentCoefficientUpdate,
) -> AssessmentCoefficientUpdate:
    rule = get_route_rule("PATCH", ASSESSMENT_COEFFICIENT_PATH)
    params = {"id_module": id_module, **update.model_dump()}
    target = queries.ASSESSMENT_TARGET
    _replace_coefficient(current_user, rule, target, update.coefficient, params)
    return update


@router.patch(
    MODULE_COEFFICIENT_PATH,
    tags=["module"],
    summary="Set a module coefficient",
    description="Coefficient of a module in a learning unit; null removes it",
    response_model=None,
)
def set_module_coefficient(
    id_module: int,
    id_learning_unit: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    update: ModuleCoefficientUpdate,
) -> ModuleCoefficientUpdate:
    rule = get_route_rule("PATCH", MODULE_COEFFICIENT_PATH)
    params = {
        "id_module": id_module,
        "id_learning_unit": id_learning_unit,
        "coefficient": update.coefficient,
    }
    _replace_coefficient(current_user, rule, queries.MODULE_TARGET, update.coefficient, params)
    return update
