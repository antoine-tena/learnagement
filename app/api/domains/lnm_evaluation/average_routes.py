"""Routes des moyennes : d'un module, d'un étudiant, des modules d'un enseignant."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from access_control.rules import get_route_rule
from api.dependencies import Rows, get_current_active_user
from models.request import SQLRequest
from models.user import User

from ._db import db_request
from .average_queries import (
    MODULE_SCOPE_SQL,
    STUDENT_SCOPE_SQL,
    TEACHER_SCOPE_SQL,
    read_graded_rows,
    read_learning_unit_links,
)
from .averages import Average, learning_unit_averages, module_averages

router = APIRouter()

MODULE_AVERAGE_PATH = "/evaluations/classical/modules/{id_module}/average"
STUDENT_AVERAGES_PATH = "/evaluations/classical/etudiants/{id_etudiant}/averages"
TEACHER_AVERAGES_PATH = "/evaluations/classical/enseignants/{id_enseignant}/averages"

_TEACHER_STUDENTS_SQL = """
    SELECT LNM_etudiant.id_etudiant,
           concat(LNM_etudiant.nom, ' ', LNM_etudiant.prenom) AS "etudiant",
           concat(LNM_filiere.nom_filiere, '_', LNM_promo.annee, '_',
               LNM_statut.nom_statut) AS "promo"
    FROM LNM_etudiant
    JOIN LNM_promo ON LNM_etudiant.id_promo = LNM_promo.id_promo
    JOIN LNM_filiere ON LNM_filiere.id_filiere = LNM_promo.id_filiere
    JOIN LNM_statut ON LNM_statut.id_statut = LNM_promo.id_statut
    WHERE LNM_etudiant.id_etudiant IN (
        SELECT eval.id_etudiant
        FROM ETU_classical_evaluation AS eval
        JOIN MAQUETTE_module AS module ON module.id_module = eval.id_module
        WHERE module.id_responsable = :id_enseignant
    )
"""


def _served(average: Average) -> dict[str, Any]:
    return {"evaluation": average.value, "is_weighted": average.is_weighted}


@router.get(
    MODULE_AVERAGE_PATH,
    tags=["student"],
    summary="Module averages",
    description="One average per student over their graded assessments, anonymous",
    response_model=None,
)
def get_classical_module_evaluation_average(
    id_module: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    rule = get_route_rule("GET", MODULE_AVERAGE_PATH)
    rows = read_graded_rows(current_user, MODULE_SCOPE_SQL, {"id_module": id_module}, rule)
    return [_served(average) for average in module_averages(rows).values()]


@router.get(
    STUDENT_AVERAGES_PATH,
    tags=["student"],
    summary="Student averages",
    description="Averages of a student per module and per learning unit",
    response_model=None,
)
def get_classical_etudiant_averages(
    id_etudiant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Rows]:
    rule = get_route_rule("GET", STUDENT_AVERAGES_PATH)
    params = {"id_etudiant": id_etudiant}
    rows = read_graded_rows(current_user, STUDENT_SCOPE_SQL, params, rule)
    names_by_module = {row["id_module"]: row for row in rows}
    averages = {id_module: avg for (_, id_module), avg in module_averages(rows).items()}
    modules = [
        {
            "id_module": id_module,
            "code_module": names_by_module[id_module]["code_module"],
            "nom": names_by_module[id_module]["nom"],
            **_served(average),
        }
        for id_module, average in averages.items()
    ]
    links = read_learning_unit_links(current_user, id_etudiant, rule)
    return {"modules": modules, "learning_units": learning_unit_averages(links, averages)}


@router.get(
    TEACHER_AVERAGES_PATH,
    tags=["enseignant"],
    summary="Averages of my modules",
    description="Average of each student in each module the teacher is responsible for",
    response_model=None,
)
def get_classical_enseignant_averages(
    id_enseignant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    rule = get_route_rule("GET", TEACHER_AVERAGES_PATH)
    params = {"id_enseignant": id_enseignant}
    rows = read_graded_rows(current_user, TEACHER_SCOPE_SQL, params, rule)
    request = SQLRequest(request=_TEACHER_STUDENTS_SQL, params=params, allowedRolesRequester=rule)
    students = {row["id_etudiant"]: row for row in db_request(current_user, request)}
    names_by_module = {row["id_module"]: row["nom"] for row in rows}
    return [
        {
            "id_etudiant": id_etudiant,
            "etudiant": students[id_etudiant]["etudiant"],
            "promo": students[id_etudiant]["promo"],
            "nom": names_by_module[id_module],
            **_served(average),
        }
        for (id_etudiant, id_module), average in module_averages(rows).items()
        if id_etudiant in students
    ]
