"""Requêtes de la saisie des coefficients."""

from dataclasses import dataclass

TEACHER_ASSESSMENTS_SQL = """
    SELECT DISTINCT eval.id_module, module.code_module, module.nom,
           eval.id_evaluation_type, kind.evaluation_name, eval.date, weight.coefficient
    FROM ETU_classical_evaluation AS eval
    JOIN MAQUETTE_module AS module ON module.id_module = eval.id_module
    JOIN LNM_evaluation_type AS kind ON kind.id_evaluation_type = eval.id_evaluation_type
    LEFT JOIN LNM_assessment_coefficient AS weight
        ON weight.id_module = eval.id_module
        AND weight.id_evaluation_type = eval.id_evaluation_type
        AND weight.date = eval.date
    WHERE module.id_responsable = :id_enseignant
    ORDER BY module.code_module, eval.date, eval.id_evaluation_type
"""

MODULE_COEFFICIENTS_SQL = """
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

    exists_sql: str
    delete_sql: str
    insert_sql: str
    missing_message: str


ASSESSMENT_TARGET = CoefficientTarget(
    exists_sql="""
        SELECT 1 FROM ETU_classical_evaluation
        WHERE id_module = :id_module AND id_evaluation_type = :id_evaluation_type
            AND date = :date
        LIMIT 1
    """,
    delete_sql="""
        DELETE FROM LNM_assessment_coefficient
        WHERE id_module = :id_module AND id_evaluation_type = :id_evaluation_type
            AND date = :date
    """,
    insert_sql="""
        INSERT INTO LNM_assessment_coefficient (id_module, id_evaluation_type, date, coefficient)
        VALUES (:id_module, :id_evaluation_type, :date, :coefficient)
    """,
    missing_message="Évaluation inconnue dans ce module",
)

MODULE_TARGET = CoefficientTarget(
    exists_sql="""
        SELECT 1 FROM MAQUETTE_module_as_learning_unit
        WHERE id_module = :id_module AND id_learning_unit = :id_learning_unit
    """,
    delete_sql="""
        DELETE FROM MAQUETTE_module_coefficient
        WHERE id_module = :id_module AND id_learning_unit = :id_learning_unit
    """,
    insert_sql="""
        INSERT INTO MAQUETTE_module_coefficient (id_module, id_learning_unit, coefficient)
        VALUES (:id_module, :id_learning_unit, :coefficient)
    """,
    missing_message="Module absent de cette UE",
)
