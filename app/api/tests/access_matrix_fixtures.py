"""Données fictives et profils pour la matrice d'accès route x profil."""

from typing import Any

from models.user import User

PROFILES: dict[str, User | None] = {
    "anonymous": None,
    "etudiant": User(
        id=101,
        prenom="Alice",
        nom="Etudiant",
        ExplicitSecondaryK="alice.etudiant",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        responsibilities=[],
    ),
    "enseignant": User(
        id=201,
        prenom="Bob",
        nom="Enseignant",
        ExplicitSecondaryK="bob.enseignant",
        main_role="enseignant",
        roles=["connected_user", "enseignant"],
        responsibilities=[],
    ),
    "responsabilites": User(
        id=202,
        prenom="Claire",
        nom="Responsable",
        ExplicitSecondaryK="claire.responsable",
        main_role="enseignant",
        roles=[
            "connected_user",
            "enseignant",
            "responsable_etudes",
            "responsable_stages",
            "relations_internationales",
        ],
        responsibilities=[
            {"type_objet": "stage", "dimensions": {"filiere": "IDU", "annee": "4"}},
            {"type_objet": "filiere", "dimensions": {"filiere": "IDU"}},
        ],
    ),
    "administratif": User(
        id=301,
        prenom="David",
        nom="Admin",
        ExplicitSecondaryK="david.admin",
        main_role="administratif",
        roles=["connected_user", "administratif", "Administrator Administrator"],
        responsibilities=[],
    ),
}

# Schéma minimal du jeu fictif pour jouer les requêtes des routes sans MySQL externe.
FAKE_DATA_SCHEMA = """
CREATE TABLE LNM_filiere (id_filiere INTEGER PRIMARY KEY, nom_filiere TEXT, id_responsable INTEGER);
CREATE TABLE LNM_statut (id_statut INTEGER PRIMARY KEY, nom_statut TEXT);
CREATE TABLE LNM_promo (
    id_promo INTEGER PRIMARY KEY, id_filiere INTEGER, id_statut INTEGER,
    annee INTEGER, site TEXT, parcour TEXT, id_responsable INTEGER
);
CREATE TABLE ExplicitSecondaryKs_LNM_promo (id_promo INTEGER PRIMARY KEY, ExplicitSecondaryK TEXT);
CREATE TABLE LNM_etudiant (
    id_etudiant INTEGER PRIMARY KEY, nom TEXT, prenom TEXT, mail TEXT,
    id_promo INTEGER, password_updated INTEGER DEFAULT 0, mobility_completed INTEGER DEFAULT 0,
    is_mobility_submitted INTEGER DEFAULT 0, mobility_eligibility INTEGER DEFAULT 1,
    z_score REAL DEFAULT 10.0, rank_z_score INTEGER DEFAULT 1
);
CREATE TABLE ExplicitSecondaryKs_LNM_etudiant (
    id_etudiant INTEGER PRIMARY KEY, ExplicitSecondaryK TEXT
);
CREATE TABLE LNM_enseignant (id_enseignant INTEGER PRIMARY KEY, nom TEXT, prenom TEXT, mail TEXT,
    `service statutaire` INTEGER DEFAULT 0, decharge INTEGER DEFAULT 0);
CREATE TABLE ExplicitSecondaryKs_LNM_enseignant (
    id_enseignant INTEGER PRIMARY KEY, ExplicitSecondaryK TEXT
);
CREATE TABLE LNM_administratif (id_administratif INTEGER PRIMARY KEY,
    nom TEXT, prenom TEXT, mail TEXT);
CREATE TABLE LNM_stage (
    id_stage INTEGER PRIMARY KEY, id_etudiant INTEGER, id_enseignant INTEGER,
    entreprise TEXT, intitule TEXT, description TEXT, ville TEXT,
    date_debut TEXT, date_fin TEXT, nature TEXT, pays TEXT
);
CREATE TABLE LNM_city (name TEXT, country TEXT, latitude REAL, longitude REAL);
CREATE TABLE LNM_calendar (
    id_calendar INTEGER PRIMARY KEY, url_name TEXT, url TEXT,
    id_etudiant INTEGER, id_enseignant INTEGER, id_administratif INTEGER
);
CREATE TABLE LNM_groupe_type (id_groupe_type INTEGER PRIMARY KEY, groupe_type TEXT);
CREATE TABLE LNM_seance_type (id_seance_type INTEGER PRIMARY KEY, type TEXT);
CREATE TABLE LNM_discipline (id_discipline INTEGER PRIMARY KEY, nom TEXT);
CREATE TABLE MAQUETTE_discipline (id_discipline INTEGER PRIMARY KEY, nom TEXT);
CREATE TABLE LNM_semestre (id_semestre INTEGER PRIMARY KEY, semestre TEXT);
CREATE TABLE MAQUETTE_learning_unit (
    id_learning_unit INTEGER PRIMARY KEY, id_promo INTEGER,
    learning_unit_code TEXT, learning_unit_name TEXT
);
CREATE TABLE MAQUETTE_module (
    id_module INTEGER PRIMARY KEY, code_module TEXT, nom TEXT,
    hCM REAL DEFAULT 0, hTD REAL DEFAULT 0, hTP REAL DEFAULT 0,
    hPROJ REAL DEFAULT 0, hPersonnelle REAL DEFAULT 0, ECTS REAL DEFAULT 3,
    id_semestre INTEGER DEFAULT 1, id_responsable INTEGER, id_discipline INTEGER DEFAULT 1
);
CREATE TABLE MAQUETTE_module_as_learning_unit (
    id_module INTEGER, id_learning_unit INTEGER
);
CREATE TABLE MAQUETTE_module_sequencage (
    id_module_sequencage INTEGER PRIMARY KEY, id_module INTEGER,
    id_seance_type INTEGER DEFAULT 1, id_groupe_type INTEGER DEFAULT 1,
    nombre INTEGER DEFAULT 1, duree_h REAL DEFAULT 2, id_intervenant_principal INTEGER
);
CREATE TABLE MAQUETTE_module_sequence (
    id_module_sequence INTEGER PRIMARY KEY, id_module_sequencage INTEGER,
    ordre INTEGER DEFAULT 1, id_intervenant_principal INTEGER
);
CREATE TABLE MAQUETTE_module_dependencies (
    id_module INTEGER, id_sequence_prev INTEGER, id_sequence_next INTEGER
);
CREATE TABLE CLASS_session (
    id_session INTEGER PRIMARY KEY, id_module_sequence INTEGER,
    id_enseignant INTEGER, schedule TEXT
);
CREATE TABLE CLASS_absence (
    id_absence INTEGER PRIMARY KEY, id_session INTEGER, id_etudiant INTEGER
);
CREATE TABLE APC_competence (
    id_competence INTEGER PRIMARY KEY, libelle_competence TEXT,
    code_competence TEXT, description TEXT
);
CREATE TABLE APC_niveau (
    id_niveau INTEGER PRIMARY KEY, id_competence INTEGER, niveau INTEGER, libelle_niveau TEXT
);
CREATE TABLE APC_apprentissage_critique (
    id_apprentissage_critique INTEGER PRIMARY KEY, id_niveau INTEGER, libelle_apprentissage TEXT
);
CREATE TABLE APC_composante_essentielle (
    id_composante INTEGER PRIMARY KEY, id_competence INTEGER, libelle_composante TEXT
);
CREATE TABLE APC_situation_professionnelle (
    id_situation INTEGER PRIMARY KEY, id_competence INTEGER, libelle_situation TEXT
);
CREATE TABLE APC_apprentissage_module (
    id_apprentissage_critique INTEGER, id_module INTEGER
);
CREATE TABLE MOB_partner_university (
    id_partner_university INTEGER PRIMARY KEY, name TEXT, country TEXT,
    city TEXT, places_available INTEGER DEFAULT 5, remaining_places INTEGER DEFAULT 5
);
CREATE TABLE MOB_wish (
    id_wish INTEGER PRIMARY KEY, id_etudiant INTEGER, id_partner_university INTEGER,
    id_semestre INTEGER DEFAULT 1, rank INTEGER DEFAULT 1, submission_date TEXT
);
CREATE TABLE MOB_assignment (
    id_assignment INTEGER PRIMARY KEY, id_etudiant INTEGER, id_partner_university INTEGER,
    id_semestre INTEGER DEFAULT 1, status TEXT DEFAULT 'assigned'
);
CREATE TABLE MOB_campaign (
    id_campaign INTEGER PRIMARY KEY, wishes_closed_at TEXT, wishes_closed_by INTEGER
);
CREATE TABLE MOB_filiere_quota
    (id_filiere INTEGER, annee_scolaire TEXT, id_semestre INTEGER, places INTEGER);

INSERT INTO LNM_filiere VALUES (1, 'IDU', 202);
INSERT INTO LNM_statut VALUES (1, 'FI');
INSERT INTO LNM_promo VALUES (1, 1, 1, 4, 'Annecy', 'IDU', 202);
INSERT INTO ExplicitSecondaryKs_LNM_promo VALUES (1, 'IDU4');
INSERT INTO LNM_etudiant VALUES
    (101, 'Etudiant', 'Alice', 'alice@etu.fr', 1, 0, 0, 0, 1, 12.0, 1);
INSERT INTO ExplicitSecondaryKs_LNM_etudiant VALUES (101, 'Alice Etudiant');
INSERT INTO LNM_enseignant VALUES (201, 'Enseignant', 'Bob', 'bob@univ.fr', 0, 0);
INSERT INTO LNM_enseignant VALUES (202, 'Responsable', 'Claire', 'claire@univ.fr', 0, 0);
INSERT INTO ExplicitSecondaryKs_LNM_enseignant VALUES (201, 'Bob Enseignant');
INSERT INTO ExplicitSecondaryKs_LNM_enseignant VALUES (202, 'Claire Responsable');
INSERT INTO LNM_administratif VALUES (301, 'Admin', 'David', 'david@univ.fr');
INSERT INTO LNM_stage VALUES
    (1, 101, 202, 'Acme', 'Dev', 'Stage', 'Annecy', '2026-06-01', '2026-08-31', 'stage', NULL);
INSERT INTO LNM_calendar VALUES (1, 'EDT', 'https://example.com/1.ics', 101, NULL, NULL);
INSERT INTO LNM_groupe_type VALUES (1, 'Promo');
INSERT INTO LNM_seance_type VALUES (1, 'CM');
INSERT INTO LNM_discipline VALUES (1, 'Informatique');
INSERT INTO MAQUETTE_learning_unit VALUES (1, 1, 'UE1', 'Informatique');
INSERT INTO MAQUETTE_module VALUES (1, 'INFO101', 'Algo', 10, 10, 10, 0, 10, 3, 1, 202, 1);
INSERT INTO MAQUETTE_module_as_learning_unit VALUES (1, 1);
INSERT INTO MAQUETTE_module_sequencage VALUES (1, 1, 1, 1, 2, 2.0, 202);
INSERT INTO MAQUETTE_module_sequence VALUES (1, 1, 1, 202);
INSERT INTO CLASS_session VALUES (1, 1, 202, '2026-10-01 08:00:00');
INSERT INTO APC_competence VALUES (1, 'Concevoir', 'C1', 'Desc');
INSERT INTO APC_niveau VALUES (1, 1, 1, 'N1');
INSERT INTO APC_apprentissage_critique VALUES (1, 1, 'AC1');
INSERT INTO MOB_partner_university VALUES (1, 'EPFL', 'Suisse', 'Lausanne', 5, 5);
INSERT INTO MOB_wish VALUES (1, 101, 1, 1, 1, '2026-11-01');
INSERT INTO MOB_assignment VALUES (1, 101, 1, 1, 'assigned');
INSERT INTO MOB_campaign VALUES (1, NULL, NULL);
INSERT INTO MOB_filiere_quota VALUES (1, '2026-2027', 8, 5);
"""

# Paramètres de chemin utilisés pour instancier les routes paramétrées dans la matrice.
PATH_PARAMS = {
    "{id}": "101",
    "{id_etudiant}": "101",
    "{id_enseignant}": "201",
    "{id_responsable}": "202",
    "{id_intervenant}": "201",
    "{id_module}": "1",
    "{id_sequencage}": "1",
    "{id_sequence}": "1",
    "{id_sequence_prev}": "1",
    "{id_sequence_next}": "2",
    "{id_session}": "1",
    "{id_stage}": "1",
    "{id_calendar}": "1",
    "{id_competence}": "1",
    "{id_metier}": "1",
    "{id_partner_university}": "1",
    "{id_semestre}": "1",
    "{nom_filiere}": "IDU",
    "{project_name}": "unknown-project",
    "{direction}": "up",
    "{status}": "accepted",
    "{category}": "remaining",
}

# Contexte de paramètres pour évaluer la règle attendue dans ROUTE_RULES.
RULE_PARAMS: dict[str, Any] = {
    "id_etudiant": 101,
    "id_enseignant": 201,
    "id_responsable": 202,
    "id_module": 1,
    "id_stage": 1,
    "user_id": 101,
    "nom_filiere": "IDU",
}

ROUTE_QUERY_PARAMS: dict[tuple[str, str], dict[str, str]] = {
    ("GET", "/university/admin/mobility-quotas"): {"annee_scolaire": "2026-2027"},
    ("GET", "/university/etudiant/{id_etudiant}/quota"): {"annee_scolaire": "2026-2027"},
}

ROUTE_PAYLOADS: dict[tuple[str, str], dict[str, Any]] = {
    ("POST", "/account-activation"): {"login": "alice.etudiant"},
    ("POST", "/admin/etudiants/"): {"nom": "Test", "prenom": "Alice", "mail": "a@etu.fr"},
    ("POST", "/admin/etudiants/import"): {
        "etudiants": [{"nom": "Test", "prenom": "Alice", "mail": "a@etu.fr"}]
    },
    ("POST", "/etudiants/{id_etudiant}/stage"): {
        "entreprise": "Acme",
        "intitule": "Dev",
        "description": "Stage",
        "ville": "Annecy",
        "date_debut": "2026-06-01",
        "date_fin": "2026-08-31",
        "nature": "stage",
    },
    ("POST", "/import/ade/sessions"): {
        "calendar": "IDU",
        "snapshot_at": "2026-10-01T02:00:00Z",
        "sessions": [
            {
                "uid": "a",
                "summary": "INFO101 (CM)",
                "start": "2026-11-10T08:00:00Z",
                "end": "2026-11-10T09:00:00Z",
            }
        ],
    },
    ("POST", "/import/scraping/disciplines"): {"disciplines": ["Informatique"]},
    ("POST", "/import/scraping/enseignants"): {
        "enseignants": [{"prenom": "Alice", "nom": "Dupont", "mail": "alice@univ.fr"}]
    },
    ("POST", "/import/scraping/modules/heures"): {
        "modules": [{"code_module": "INFO101", "h_cm": 12}]
    },
    ("POST", "/import/scraping/semestres"): {"semestres": [{"id_semestre": 5, "semestre": "S5"}]},
    ("PATCH", "/etudiants/{id_etudiant}/stages/{id_stage}"): {"id_enseignant": 202},
    ("PATCH", "/module/{id_module}"): {"id_responsable": 202},
    ("POST", "/modules"): {
        "code_module": "INFO999",
        "nom": "Test",
        "semestre": 1,
        "id_discipline": 1,
    },
    ("POST", "/modules/{id_module}/dependencies"): {
        "id_sequence_prev": 1,
        "id_sequence_next": 2,
    },
    ("POST", "/modules/{id_module}/sequencage"): {
        "nombre": 1,
        "id_seance_type": 1,
        "id_groupe_type": 1,
        "duree_h": 2.0,
    },
    ("PATCH", "/modules/{id_module}/sequencages/{id_sequencage}"): {
        "id_intervenant_principal": 202
    },
    ("PATCH", "/modules/{id_module}/sequences/{id_sequence}"): {"id_intervenant_principal": 202},
    ("PATCH", "/modules/{id_module}/sessions/{id_session}"): {"id_enseignant": 202},
    ("POST", "/university/admin"): {"name": "EPFL", "country": "Suisse"},
    ("POST", "/university/admin/assignment/run"): {"annee_scolaire": "2026-2027"},
    ("POST", "/university/admin/mobility-quotas"): {
        "annee_scolaire": "2026-2027",
        "quotas": [{"id_filiere": 1, "id_semestre": 1, "places": 5}],
    },
    ("POST", "/university/admin/mobility/update-assignment-status"): {
        "id_assignment": 1,
        "new_status": "accepted",
    },
    ("PUT", "/university/admin/{id_partner_university}"): {"name": "EPFL", "country": "Suisse"},
    ("POST", "/university/etudiant/{id_etudiant}/assignment/decision"): {"decision": "accept"},
    ("POST", "/user/{id}/calendars"): {"url": "https://ade-usmb-ro.grenet.fr/1.ics"},
    ("PATCH", "/user/{id}/calendars/{id_calendar}"): {"url": "https://ade-usmb-ro.grenet.fr/1.ics"},
}
