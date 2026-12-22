"""Paquet des routes de compétences APC et d'évaluations."""

from fastapi import APIRouter

from api.dependencies import db_request

from .average_routes import (
    get_classical_enseignant_averages,
    get_classical_etudiant_averages,
    get_classical_module_evaluation_average,
)
from .average_routes import router as _averages_router
from .coefficient_routes import (
    get_classical_enseignant_assessments,
    get_module_coefficients,
    set_assessment_coefficient,
    set_module_coefficient,
)
from .coefficient_routes import router as _coefficients_router
from .competence import router as _competence_router
from .competence import tree_competence, tree_competence_big
from .evaluations import (
    get_apc_etudiant_evaluation,
    get_classical_etudiant_evaluation,
    get_classical_evaluations_enseignant,
    get_classical_module_evaluation,
)
from .evaluations import router as _evaluations_router

router = APIRouter()
router.include_router(_competence_router)
router.include_router(_evaluations_router)
router.include_router(_averages_router)
router.include_router(_coefficients_router)

__all__ = [
    "db_request",
    "get_apc_etudiant_evaluation",
    "get_classical_enseignant_assessments",
    "get_classical_enseignant_averages",
    "get_classical_etudiant_averages",
    "get_classical_etudiant_evaluation",
    "get_classical_evaluations_enseignant",
    "get_classical_module_evaluation",
    "get_classical_module_evaluation_average",
    "get_module_coefficients",
    "router",
    "set_assessment_coefficient",
    "set_module_coefficient",
    "tree_competence",
    "tree_competence_big",
]
