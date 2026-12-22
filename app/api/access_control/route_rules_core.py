from access_control.predicates import (
    is_current_user_filiere_responsible,
    is_current_user_internship_responsible_for_stage,
    is_current_user_internship_responsible_for_student,
    is_current_user_module_participant,
    is_current_user_responsible_for_student,
)
from access_control.types import AccessRule

ROUTE_RULES_CORE: dict[tuple[str, str], AccessRule] = {
    ("GET", "/"): "anonymous",
    ("GET", "/health"): "anonymous",
    ("GET", "/api/health"): "anonymous",
    ("POST", "/token"): "anonymous",
    ("POST", "/token-cas"): "anonymous",
    ("POST", "/token-oidc"): "anonymous",
    ("POST", "/logout"): "anonymous",
    ("POST", "/account-activation"): ["administratif"],
    ("POST", "/account-activation/confirm"): "anonymous",
    ("GET", "/access_auth"): ["administratif"],
    ("GET", "/access_auth_tree"): ["administratif"],
    ("GET", "/access_auth_tree_sqlglot"): ["administratif"],
    ("GET", "/acp_kpi"): ["connected_user"],
    ("POST", "/admin/etudiants/"): ["Administrator Administrator"],
    ("POST", "/admin/etudiants/import"): ["Administrator Administrator"],
    ("GET", "/apc/ac_modules"): ["connected_user"],
    ("GET", "/apc/apprentissages"): ["connected_user"],
    ("GET", "/apc/competences"): ["connected_user"],
    ("GET", "/apc/composantes"): ["connected_user"],
    ("GET", "/apc/modules"): ["connected_user"],
    ("GET", "/apc/niveaux"): ["connected_user"],
    ("GET", "/apc/situations"): ["connected_user"],
    ("GET", "/competence"): ["connected_user"],
    ("GET", "/competence_ac"): ["connected_user"],
    ("GET", "/competence_big"): ["connected_user"],
    ("GET", "/competence_ce"): ["connected_user"],
    ("GET", "/disciplines"): ["connected_user"],
    ("GET", "/enseignant/{id_enseignant}/filieres"): {
        "roles": ["responsable_etudes"],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/enseignant/{id_enseignant}/module_responsabilities"): {
        "roles": ["responsable_etudes"],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/enseignant_responsabilite"): ["connected_user"],
    ("GET", "/enseignant_sans_cours"): ["administratif"],
    ("GET", "/enseignants"): ["connected_user"],
    ("GET", "/enseignants/charge"): ["administratif"],
    ("GET", "/enseignants/{id_enseignant}/charge"): {
        "roles": ["administratif"],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/enseignants/{id_enseignant}/rendus"): {
        "roles": [],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/enseignants/{id_enseignant}/stages"): {
        "roles": ["responsable_etudes", "responsable_stages"],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/etudiants"): ["connected_user"],
    ("GET", "/etudiants/absences"): {"roles": ["responsable_etudes"]},
    ("GET", "/etudiants/stage_assignable"): {
        "roles": ["responsable_etudes"],
        "any": [{"type_objet": "stage", "filiere": "any", "annee": "any"}],
    },
    ("GET", "/etudiants/stages"): ["responsable_etudes", "responsable_stages", "enseignant"],
    ("GET", "/etudiants/stages/locations"): {
        "roles": ["responsable_etudes", "responsable_stages"],
        "any": [{"type_objet": "stage", "filiere": "any", "annee": "any"}],
    },
    ("GET", "/etudiants/without_stage"): ["responsable_etudes", "responsable_stages"],
    ("GET", "/etudiants/{id_etudiant}"): {
        "roles": ["responsable_etudes"],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
        "predicate": is_current_user_responsible_for_student,
    },
    ("GET", "/etudiants/{id_etudiant}/absences"): {
        "roles": ["responsable_etudes"],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/etudiants/{id_etudiant}/edt"): {
        "roles": ["administratif"],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/etudiants/{id_etudiant}/load"): {
        "roles": ["administratif", "enseignant"],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/etudiants/{id_etudiant}/pastedt"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/etudiants/{id_etudiant}/polypoints"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/etudiants/{id_etudiant}/rendus"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("POST", "/etudiants/{id_etudiant}/stage"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_internship_responsible_for_student,
    },
    ("GET", "/etudiants/{id_etudiant}/stages"): {
        "roles": ["responsable_etudes", "responsable_stages"],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("DELETE", "/etudiants/{id_etudiant}/stages/{id_stage}"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_internship_responsible_for_stage,
    },
    ("PATCH", "/etudiants/{id_etudiant}/stages/{id_stage}"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_internship_responsible_for_stage,
    },
    ("GET", "/evaluations/apc/etudiants/{id_etudiant}"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/evaluations/classical/enseignants/{id_enseignant}"): {
        "roles": [],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/evaluations/classical/enseignants/{id_enseignant}/assessments"): {
        "roles": [],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/evaluations/classical/enseignants/{id_enseignant}/averages"): {
        "roles": [],
        "owner": {"role": "enseignant", "id": "id_enseignant"},
    },
    ("GET", "/evaluations/classical/etudiants/{id_etudiant}/averages"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/evaluations/classical/etudiants/{id_etudiant}"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/evaluations/classical/modules/{id_module}"): {
        "roles": [],
        "predicate": is_current_user_module_participant,
    },
    ("GET", "/evaluations/classical/modules/{id_module}/average"): {
        "roles": [],
        "predicate": is_current_user_module_participant,
    },
    ("GET", "/filiere/competence/{id_competence}/composantes_essentielles"): "anonymous",
    ("GET", "/filiere/{nom_filiere}/competences"): "anonymous",
    ("GET", "/filieres"): "anonymous",
    ("GET", "/filieres/dags"): "anonymous",
    ("GET", "/filieres/dags/graph"): "anonymous",
    ("GET", "/filieres/stages"): {
        "roles": ["responsable_etudes"],
        "any": [{"type_objet": "stage", "filiere": "any", "annee": "any"}],
    },
    ("GET", "/filieres/{nom_filiere}/maquette"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_filiere_responsible,
    },
    ("GET", "/groupe_types"): ["connected_user"],
    ("GET", "/import/ade/unrecognized"): ["administratif"],
    ("POST", "/import/ade/sessions"): ["administratif"],
    ("POST", "/import/scraping/disciplines"): ["administratif"],
    ("POST", "/import/scraping/enseignants"): ["administratif"],
    ("POST", "/import/scraping/modules/heures"): ["administratif"],
    ("POST", "/import/scraping/semestres"): ["administratif"],
    ("GET", "/m2c3"): ["connected_user"],
}
