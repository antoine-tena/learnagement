"""Ce que les routes de notes ajoutent au jeu de la matrice d'accès."""

from typing import Any

GRADES_SCHEMA = """
CREATE TABLE IF NOT EXISTS ETU_classical_evaluation (
    id_etudiant INTEGER, id_evaluation_type INTEGER, evaluation NUMERIC, date TEXT,
    id_module INTEGER, assessment_status TEXT DEFAULT 'graded'
);
CREATE TABLE IF NOT EXISTS LNM_evaluation_type (
    id_evaluation_type INTEGER PRIMARY KEY, evaluation_name TEXT
);
CREATE TABLE LNM_assessment_coefficient (
    id_module INTEGER, id_evaluation_type INTEGER, date TEXT, coefficient NUMERIC
);
CREATE TABLE MAQUETTE_module_coefficient (
    id_module INTEGER, id_learning_unit INTEGER, coefficient NUMERIC
);
"""

GRADES_PAYLOADS: dict[tuple[str, str], dict[str, Any]] = {
    ("PATCH", "/modules/{id_module}/assessments/coefficient"): {
        "id_evaluation_type": 1,
        "date": "2026-10-01T10:00:00",
        "coefficient": None,
    },
    ("PATCH", "/modules/{id_module}/learning-units/{id_learning_unit}/coefficient"): {
        "coefficient": None
    },
}
