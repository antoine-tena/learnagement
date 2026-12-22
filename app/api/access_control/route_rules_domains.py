from access_control.predicates import is_current_user_module_responsible
from access_control.types import AccessRule

ROUTE_RULES_DOMAINS: dict[tuple[str, str], AccessRule] = {
    ("GET", "/learning-units/module-coefficients"): ["administratif", "responsable_etudes"],
    ("PATCH", "/modules/{id_module}/assessments/coefficient"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_module_responsible,
    },
    ("PATCH", "/modules/{id_module}/learning-units/{id_learning_unit}/coefficient"): [
        "administratif",
        "responsable_etudes",
    ],
    ("GET", "/maquette_vs_sequencage"): ["administratif", "responsable_etudes"],
    ("GET", "/maquette_vs_sequencage/{id_responsable}"): {
        "roles": ["administratif", "responsable_etudes"],
        "owner": {"role": "enseignant", "id": "id_responsable"},
    },
    ("GET", "/metier"): ["connected_user"],
    ("GET", "/metier_ac/{id_metier}"): ["connected_user"],
    ("PATCH", "/module/{id_module}"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_module_responsible,
    },
    ("GET", "/module/{id_module}/apc"): ["connected_user"],
    ("GET", "/module_detail_ects"): ["administratif"],
    ("GET", "/module_sans_apprentissage_critique"): ["administratif"],
    ("GET", "/module_sans_unite_d_enseignement"): ["administratif"],
    ("POST", "/modules"): ["responsable_etudes"],
    ("GET", "/modules/etudiants/{id_etudiant}"): ["connected_user"],
    ("GET", "/modules/gantt/etudiant/{id_etudiant}"): ["connected_user"],
    ("GET", "/modules/gantt/{id_responsable}"): {"roles": ["enseignant", "administratif"]},
    ("GET", "/modules/intervenants"): ["connected_user"],
    ("GET", "/modules/intervenants/{id_intervenant}"): {"roles": ["enseignant", "administratif"]},
    ("GET", "/modules/responsables"): ["connected_user"],
    ("GET", "/modules/responsables/{id_responsable}"): {"roles": ["enseignant", "administratif"]},
    ("GET", "/modules/sequencages/{id_responsable}"): {"roles": ["enseignant", "administratif"]},
    ("GET", "/modules/sequences/{id_responsable}"): {"roles": ["enseignant", "administratif"]},
    ("GET", "/modules/sessions/{id_responsable}"): {"roles": ["enseignant", "administratif"]},
    ("GET", "/modules/{id_module}/dependencies"): ["connected_user"],
    ("POST", "/modules/{id_module}/dependencies"): {
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_module_responsible,
    },
    ("DELETE", "/modules/{id_module}/dependencies/{id_sequence_prev}/{id_sequence_next}"): {
        "roles": [],
        "predicate": is_current_user_module_responsible,
    },
    ("POST", "/modules/{id_module}/sequencage"): {
        "roles": [],
        "predicate": is_current_user_module_responsible,
    },
    ("DELETE", "/modules/{id_module}/sequencages/{id_sequencage}"): {
        "roles": [],
        "predicate": is_current_user_module_responsible,
    },
    ("PATCH", "/modules/{id_module}/sequencages/{id_sequencage}"): {
        "roles": [],
        "predicate": is_current_user_module_responsible,
    },
    ("GET", "/modules/{id_module}/sequence_dependencies"): ["connected_user"],
    ("GET", "/modules/{id_module}/sequences"): ["connected_user"],
    ("PATCH", "/modules/{id_module}/sequences/{id_sequence}"): {
        "roles": [],
        "predicate": is_current_user_module_responsible,
    },
    ("PATCH", "/modules/{id_module}/sessions/{id_session}"): {
        "roles": [],
        "predicate": is_current_user_module_responsible,
    },
    ("GET", "/person_id_duplicates"): ["administratif"],
    ("GET", "/projects/auth"): "anonymous",
    ("POST", "/projects/{project_name}/pass"): ["connected_user"],
    ("GET", "/promos"): ["connected_user"],
    ("GET", "/seance_types"): ["connected_user"],
    ("GET", "/session_reference_corruption"): ["administratif"],
    ("GET", "/session_sans_intervenant"): ["administratif"],
    ("GET", "/statuts"): ["connected_user"],
    ("GET", "/university"): "anonymous",
    ("POST", "/university/admin"): ["relations_internationales"],
    ("POST", "/university/admin/assignment/run"): ["relations_internationales"],
    ("GET", "/university/admin/assignment/status"): ["relations_internationales"],
    ("GET", "/university/admin/assignments/export"): ["relations_internationales"],
    ("GET", "/university/admin/campaign/doublant/{id_etudiant}"): ["relations_internationales"],
    ("POST", "/university/admin/campaign/launch"): ["relations_internationales"],
    ("GET", "/university/admin/catalog"): ["connected_user"],
    ("GET", "/university/admin/mobility-quotas"): ["relations_internationales"],
    ("POST", "/university/admin/mobility-quotas"): ["relations_internationales"],
    ("GET", "/university/admin/mobility/assigned-students"): ["relations_internationales"],
    ("GET", "/university/admin/mobility/assigned-students/export/{status}"): [
        "relations_internationales"
    ],
    ("POST", "/university/admin/mobility/assignment/close"): ["relations_internationales"],
    ("GET", "/university/admin/mobility/diagnostics"): ["relations_internationales"],
    ("GET", "/university/admin/mobility/diagnostics/export/{category}"): [
        "relations_internationales"
    ],
    ("POST", "/university/admin/mobility/reset-wishes/{id_etudiant}"): [
        "relations_internationales"
    ],
    ("GET", "/university/admin/mobility/submitted-students"): ["relations_internationales"],
    ("GET", "/university/admin/mobility/unassigned-students/export"): ["relations_internationales"],
    ("POST", "/university/admin/mobility/update-assignment-status"): ["relations_internationales"],
    ("GET", "/university/admin/places/export"): ["relations_internationales"],
    ("GET", "/university/admin/wishes"): ["relations_internationales"],
    ("GET", "/university/admin/wishes/export"): ["relations_internationales"],
    ("POST", "/university/admin/wishes/force-submit"): ["relations_internationales"],
    ("PUT", "/university/admin/{id_partner_university}"): ["relations_internationales"],
    ("GET", "/university/etudiant/{id_etudiant}"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/university/etudiant/{id_etudiant}/assignment"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("POST", "/university/etudiant/{id_etudiant}/assignment/decision"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/university/etudiant/{id_etudiant}/campaign-status"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/university/etudiant/{id_etudiant}/quota"): {
        "roles": ["relations_internationales"],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/university/school-year"): ["connected_user"],
    ("POST", "/university/etudiant/{id_etudiant}/wish/{id_partner_university}"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    (
        "DELETE",
        "/university/etudiant/{id_etudiant}/wish/{id_partner_university}/semestre/{id_semestre}",
    ): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    (
        "POST",
        "/university/etudiant/{id_etudiant}/wish/{id_partner_university}/semestre/{id_semestre}/move/{direction}",
    ): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/university/etudiant/{id_etudiant}/wishes"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("POST", "/university/etudiant/{id_etudiant}/wishes/submit"): {
        "roles": [],
        "owner": {"role": "etudiant", "id": "id_etudiant"},
    },
    ("GET", "/user/{id}/calendars"): {
        "roles": [],
        "owner": {"role": "any", "id": "user_id"},
    },
    ("GET", "/user/{id}/calendars/events"): {
        "roles": [],
        "owner": {"role": "any", "id": "user_id"},
    },
    ("POST", "/user/{id}/calendars"): {
        "roles": [],
        "owner": {"role": "any", "id": "user_id"},
    },
    ("PATCH", "/user/{id}/calendars/{id_calendar}"): {
        "roles": [],
        "owner": {"role": "any", "id": "user_id"},
    },
}
