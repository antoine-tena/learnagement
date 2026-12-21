"""Lectures dont les moyennes ont besoin."""

from typing import Any

from models.request import SQLRequest
from models.user import User

from ._db import db_request
from .averages import AssessmentStatus

_SAME_ASSESSMENT = """
        {coefficient}.id_module = {grade}.id_module
    AND {coefficient}.id_evaluation_type = {grade}.id_evaluation_type
    AND {coefficient}.date = {grade}.date
"""

# Les évaluations notées, chacune avec son coefficient, et de quoi savoir si une autre évaluation
# notée du même module n'en a pas.
_GRADED_ROWS = f"""
    SELECT eval.id_etudiant, eval.id_module, eval.evaluation, weight.coefficient,
           module.code_module, module.nom,
           EXISTS (
               SELECT 1
               FROM ETU_classical_evaluation AS sibling
               LEFT JOIN LNM_assessment_coefficient AS sibling_weight
                   ON {_SAME_ASSESSMENT.format(coefficient="sibling_weight", grade="sibling")}
               WHERE sibling.id_module = eval.id_module
                 AND sibling.assessment_status = '{AssessmentStatus.GRADED}'
                 AND sibling_weight.coefficient IS NULL
           ) AS is_coefficient_missing
    FROM ETU_classical_evaluation AS eval
    JOIN MAQUETTE_module AS module ON module.id_module = eval.id_module
    LEFT JOIN LNM_assessment_coefficient AS weight
        ON {_SAME_ASSESSMENT.format(coefficient="weight", grade="eval")}
    WHERE eval.assessment_status = '{AssessmentStatus.GRADED}'
"""

MODULE_SCOPE = "eval.id_module = %(id_module)s"
STUDENT_SCOPE = "eval.id_etudiant = %(id_etudiant)s"
TEACHER_SCOPE = "module.id_responsable = %(id_enseignant)s"

_LEARNING_UNIT_LINKS = """
    SELECT unit.id_learning_unit, unit.learning_unit_code, unit.learning_unit_name,
           link.id_module, weight.coefficient
    FROM LNM_etudiant AS student
    JOIN MAQUETTE_learning_unit AS unit ON unit.id_promo = student.id_promo
    JOIN MAQUETTE_module_as_learning_unit AS link
        ON link.id_learning_unit = unit.id_learning_unit
    LEFT JOIN MAQUETTE_module_coefficient AS weight
        ON weight.id_module = link.id_module AND weight.id_learning_unit = link.id_learning_unit
    WHERE student.id_etudiant = %(id_etudiant)s
"""


def read_graded_rows(
    user: User, scope: str, params: dict[str, Any], rule: object
) -> list[dict[str, Any]]:
    """Les évaluations notées d'un module, d'un étudiant ou des modules d'un enseignant."""
    request = f"{_GRADED_ROWS} AND {scope}"
    return db_request(user, SQLRequest(request=request, params=params, allowedRolesRequester=rule))


def read_learning_unit_links(user: User, id_etudiant: int, rule: object) -> list[dict[str, Any]]:
    """Les modules de chaque UE de la promo de l'étudiant, avec leur coefficient."""
    request = SQLRequest(
        request=_LEARNING_UNIT_LINKS,
        params={"id_etudiant": id_etudiant},
        allowedRolesRequester=rule,
    )
    return db_request(user, request)
