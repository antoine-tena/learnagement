"""Lectures dont les moyennes ont besoin."""

from typing import Any

from models.request import SQLRequest
from models.user import User

from ._db import db_request

# Les évaluations notées, chacune avec son coefficient, et de quoi savoir si une autre évaluation
# notée du même module n'en a pas.
_GRADED_ROWS_SQL = """
    SELECT eval.id_etudiant, eval.id_module, eval.evaluation, weight.coefficient,
           module.code_module, module.nom,
           EXISTS (
               SELECT 1
               FROM ETU_classical_evaluation AS sibling
               LEFT JOIN LNM_assessment_coefficient AS sibling_weight
                   ON sibling_weight.id_module = sibling.id_module
                   AND sibling_weight.id_evaluation_type = sibling.id_evaluation_type
                   AND sibling_weight.date = sibling.date
               WHERE sibling.id_module = eval.id_module
                 AND sibling.assessment_status = 'graded'
                 AND sibling_weight.coefficient IS NULL
           ) AS is_coefficient_missing
    FROM ETU_classical_evaluation AS eval
    JOIN MAQUETTE_module AS module ON module.id_module = eval.id_module
    LEFT JOIN LNM_assessment_coefficient AS weight
        ON weight.id_module = eval.id_module
        AND weight.id_evaluation_type = eval.id_evaluation_type
        AND weight.date = eval.date
    WHERE eval.assessment_status = 'graded'
"""

MODULE_SCOPE_SQL = " AND eval.id_module = :id_module"
STUDENT_SCOPE_SQL = " AND eval.id_etudiant = :id_etudiant"
TEACHER_SCOPE_SQL = " AND module.id_responsable = :id_enseignant"

_LEARNING_UNIT_LINKS_SQL = """
    SELECT unit.id_learning_unit, unit.learning_unit_code, unit.learning_unit_name,
           link.id_module, weight.coefficient
    FROM LNM_etudiant AS student
    JOIN MAQUETTE_learning_unit AS unit ON unit.id_promo = student.id_promo
    JOIN MAQUETTE_module_as_learning_unit AS link
        ON link.id_learning_unit = unit.id_learning_unit
    LEFT JOIN MAQUETTE_module_coefficient AS weight
        ON weight.id_module = link.id_module AND weight.id_learning_unit = link.id_learning_unit
    WHERE student.id_etudiant = :id_etudiant
"""


def read_graded_rows(
    user: User, scope_sql: str, params: dict[str, Any], rule: object
) -> list[dict[str, Any]]:
    """Les évaluations notées d'un module, d'un étudiant ou des modules d'un enseignant."""
    request = SQLRequest(
        request=_GRADED_ROWS_SQL + scope_sql, params=params, allowedRolesRequester=rule
    )
    return db_request(user, request)


def read_learning_unit_links(user: User, id_etudiant: int, rule: object) -> list[dict[str, Any]]:
    """Les modules de chaque UE de la promo de l'étudiant, avec leur coefficient."""
    request = SQLRequest(
        request=_LEARNING_UNIT_LINKS_SQL,
        params={"id_etudiant": id_etudiant},
        allowedRolesRequester=rule,
    )
    return db_request(user, request)
