"""Paquet de vérification de cohérence des données."""

from .routes import (
    check_lnm_enseignant_sans_cours,
    check_maquette_module_without_learning_unit,
    maquette_vs_sequencage,
    maquette_vs_sequencage_by_id_resp,
    module_detail_ects,
    module_sans_apprentissage_critique,
    requests,
    router,
    session_reference_corruption,
    session_sans_intervenant,
)

# Lues par l'extraction des droits (`system.access_auth`)
ACCESS_QUERIES = requests

__all__ = [
    "ACCESS_QUERIES",
    "check_lnm_enseignant_sans_cours",
    "check_maquette_module_without_learning_unit",
    "maquette_vs_sequencage",
    "maquette_vs_sequencage_by_id_resp",
    "module_detail_ects",
    "module_sans_apprentissage_critique",
    "requests",
    "router",
    "session_reference_corruption",
    "session_sans_intervenant",
]
