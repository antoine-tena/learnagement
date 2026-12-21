"""Requêtes de la saisie des coefficients."""

from dataclasses import dataclass

TEACHER_ASSESSMENTS = """
    SELECT DISTINCT eval.id_module, module.code_module, module.nom,
           eval.id_evaluation_type, kind.evaluation_name,
           DATE_FORMAT(eval.date, '%Y-%m-%dT%H:%i:%s') AS "date",
           weight.coefficient
    FROM ETU_classical_evaluation AS eval
    JOIN MAQUETTE_module AS module ON module.id_module = eval.id_module
    JOIN LNM_evaluation_type AS kind ON kind.id_evaluation_type = eval.id_evaluation_type
    LEFT JOIN LNM_assessment_coefficient AS weight
        ON weight.id_module = eval.id_module
        AND weight.id_evaluation_type = eval.id_evaluation_type
        AND weight.date = eval.date
    WHERE module.id_responsable = %(id_enseignant)s
"""

MODULE_COEFFICIENTS = """
    SELECT link.id_module, module.code_module, module.nom,
           link.id_learning_unit, unit.learning_unit_code, unit.learning_unit_name,
           weight.coefficient
    FROM MAQUETTE_module_as_learning_unit AS link
    JOIN MAQUETTE_module AS module ON module.id_module = link.id_module
    JOIN MAQUETTE_learning_unit AS unit ON unit.id_learning_unit = link.id_learning_unit
    LEFT JOIN MAQUETTE_module_coefficient AS weight
        ON weight.id_module = link.id_module AND weight.id_learning_unit = link.id_learning_unit
    ORDER BY unit.learning_unit_code, module.code_module
"""


@dataclass(frozen=True)
class CoefficientTarget:
    """Ce à quoi un coefficient s'attache : vérifier qu'il existe, puis remplacer la ligne."""

    exists: str
    delete: str
    insert: str
    missing_message: str


_ASSESSMENT_KEY = """
    id_module = %(id_module)s
    AND id_evaluation_type = %(id_evaluation_type)s
    AND date = %(date)s
"""

ASSESSMENT_TARGET = CoefficientTarget(
    exists=f"SELECT 1 FROM ETU_classical_evaluation WHERE {_ASSESSMENT_KEY} LIMIT 1",
    delete=f"DELETE FROM LNM_assessment_coefficient WHERE {_ASSESSMENT_KEY}",
    insert="""
        INSERT INTO LNM_assessment_coefficient (id_module, id_evaluation_type, date, coefficient)
        VALUES (%(id_module)s, %(id_evaluation_type)s, %(date)s, %(coefficient)s)
    """,
    missing_message="Évaluation inconnue dans ce module",
)

_LINK_KEY = "id_module = %(id_module)s AND id_learning_unit = %(id_learning_unit)s"

MODULE_TARGET = CoefficientTarget(
    exists=f"SELECT 1 FROM MAQUETTE_module_as_learning_unit WHERE {_LINK_KEY}",
    delete=f"DELETE FROM MAQUETTE_module_coefficient WHERE {_LINK_KEY}",
    insert="""
        INSERT INTO MAQUETTE_module_coefficient (id_module, id_learning_unit, coefficient)
        VALUES (%(id_module)s, %(id_learning_unit)s, %(coefficient)s)
    """,
    missing_message="Module absent de cette UE",
)
