"""
Création d'un stage (POST /etudiants/{id_etudiant}/stage) selon la
responsabilité « stage » de l'enseignant.

Règle attendue : une dimension présente dans la responsabilité restreint le
périmètre, une dimension absente est un joker.

    responsabilité stage {}                         → tout étudiant
    responsabilité stage {filiere: IDU}             → tout étudiant IDU
    responsabilité stage {filiere: IDU, annee: 3}   → tout étudiant IDU de 3e année

Le périmètre est évalué sur la filière / l'année RÉELLES de l'étudiant
(LNM_etudiant → LNM_promo → LNM_filiere), jamais sur le corps de la requête.

Pour ajouter un cas : ajouter un profil dans PROFILES et/ou un étudiant dans
STUDENTS ; la matrice de tests est générée à partir de la règle ci-dessus.
"""
import re
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from access_control.checker import check_access
from api.dependencies import get_current_active_user
from models.user import User
from user import LNM_etudiant, LNM_internship  # noqa: F401 (enregistre les routes stage)

# ─────────────────────────────────────────────
# Jeu de données
# ─────────────────────────────────────────────

FILIERES = {1: "IDU", 2: "SEA"}

# id_promo: (id_filiere, annee)
PROMOS = {
    10: (1, 3),   # IDU3
    11: (1, 4),   # IDU4
    20: (2, 3),   # SEA3
    21: (2, 4),   # SEA4
}

# id_etudiant: (nom, id_promo)
STUDENTS = {
    101: ("Etu IDU3", 10),
    102: ("Etu IDU4", 11),
    201: ("Etu SEA3", 20),
    202: ("Etu SEA4", 21),
}


def _schema() -> str:
    sql = """
    CREATE TABLE LNM_filiere (id_filiere INTEGER PRIMARY KEY, nom_filiere TEXT);
    CREATE TABLE LNM_promo   (id_promo INTEGER PRIMARY KEY, id_filiere INTEGER, annee INTEGER);
    CREATE TABLE LNM_etudiant(id_etudiant INTEGER PRIMARY KEY, nom TEXT, prenom TEXT,
                              mail TEXT, id_promo INTEGER);
    CREATE TABLE LNM_stage (
        id_stage INTEGER PRIMARY KEY AUTOINCREMENT,
        entreprise TEXT NOT NULL, intitule TEXT NOT NULL, description TEXT NOT NULL,
        ville TEXT NOT NULL, date_debut TEXT NOT NULL, date_fin TEXT NOT NULL,
        nature TEXT NOT NULL, id_etudiant INTEGER NOT NULL, id_enseignant INTEGER,
        UNIQUE (entreprise, intitule));
    """
    sql += "".join(f"INSERT INTO LNM_filiere VALUES ({i}, '{n}');\n" for i, n in FILIERES.items())
    sql += "".join(f"INSERT INTO LNM_promo VALUES ({i}, {f}, {a});\n" for i, (f, a) in PROMOS.items())
    sql += "".join(
        f"INSERT INTO LNM_etudiant VALUES ({i}, '{n}', '{n}', 'e{i}@x.fr', {p});\n"
        for i, (n, p) in STUDENTS.items()
    )
    return sql


def student_scope(id_etudiant: int) -> dict[str, str]:
    """Dimensions réelles de l'étudiant, au format des responsabilités (valeurs str)."""
    id_filiere, annee = PROMOS[STUDENTS[id_etudiant][1]]
    return {"filiere": FILIERES[id_filiere], "annee": str(annee)}


# ─────────────────────────────────────────────
# Profils enseignants
#   Format de user.responsibilities = sortie de load_enseignant_responsibilities
#   Volontairement SANS le rôle "responsable_stages" : seule la responsabilité compte.
# ─────────────────────────────────────────────

def make_teacher(id_: int, name: str, responsibilities: list[dict]) -> User:
    return User(
        id=id_, prenom=name, nom=name, ExplicitSecondaryK=name,
        main_role="enseignant", roles=["connected_user", "enseignant", name],
        responsibilities=responsibilities,
    )


def stage(**dims) -> dict:
    return {"type_objet": "stage", "dimensions": dims}


PROFILES = {
    "resp_stage_global": [stage()],
    "resp_stage_IDU":    [stage(filiere="IDU")],
    "resp_stage_IDU_3":  [stage(filiere="IDU", annee="3")],
    "resp_stage_IDU_4":  [stage(filiere="IDU", annee="4")],
    "resp_stage_SEA_4":  [stage(filiere="SEA", annee="4")],
    "resp_stage_annee_4": [stage(annee="4")],
    # plusieurs responsabilités : union des périmètres
    "resp_stage_IDU_3_et_SEA": [stage(filiere="IDU", annee="3"), stage(filiere="SEA")],
}

# Profils qui ne doivent jamais pouvoir créer de stage
NO_STAGE_PROFILES = {
    "sans_responsabilite": [],
    "resp_autre_objet_IDU": [{"type_objet": "module", "dimensions": {"filiere": "IDU"}}],
}


def is_covered(responsibilities: list[dict], id_etudiant: int) -> bool:
    """Oracle = spécification : une des responsabilités stage couvre l'étudiant."""
    scope = student_scope(id_etudiant)
    return any(
        r["type_objet"] in ("stage", "all")
        and all(scope.get(dim) == val for dim, val in r["dimensions"].items())
        for r in responsibilities
    )


MATRIX = [
    pytest.param(profile, id_etu, is_covered(resps, id_etu),
                 id=f"{profile}-{STUDENTS[id_etu][0].replace(' ', '_')}")
    for profile, resps in PROFILES.items()
    for id_etu in STUDENTS
]


# ─────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────

@pytest.fixture
def db(monkeypatch):
    conn = sqlite3.connect(":memory:", check_same_thread=False)  # TestClient = autre thread
    conn.row_factory = sqlite3.Row
    conn.executescript(_schema())

    def fake_db_request(requester, request):
        check_access(request=request, user=requester)             # vraie règle d'accès
        sql = re.sub(r"%\((\w+)\)s", r":\1", request.request)     # pyformat → nommé
        cur = conn.execute(sql, request.params or {})
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        conn.commit()
        return rows

    monkeypatch.setattr(LNM_etudiant.student_internships, "db_request", fake_db_request)
    monkeypatch.setattr(LNM_internship, "db_request", fake_db_request)
    monkeypatch.setattr("api.dependencies.db_request", fake_db_request)  # pour les prédicats
    yield conn
    conn.close()


@pytest.fixture
def call_as(db):
    app = FastAPI()
    app.include_router(LNM_etudiant.router)
    client = TestClient(app, raise_server_exceptions=False)

    def _call(user, method, url, **kwargs):
        app.dependency_overrides[get_current_active_user] = lambda: user
        return client.request(method, url, **kwargs)

    return _call


def stage_body(id_etudiant: int, **extra) -> dict:
    return {
        "entreprise": "ACME",
        "intitule": f"Stage {id_etudiant}",
        "description": "desc",
        "ville": "Annecy",
        "date_debut": "2027-04-01",
        "date_fin": "2027-08-31",
        "nature": "ingénieur",
        **extra,
    }


def stages_of(db, id_etudiant: int) -> int:
    return db.execute(
        "SELECT COUNT(*) FROM LNM_stage WHERE id_etudiant = ?", (id_etudiant,)
    ).fetchone()[0]


def post_stage(call_as, user, id_etudiant, **extra):
    return call_as(user, "POST", f"/etudiants/{id_etudiant}/stage",
                   json=stage_body(id_etudiant, **extra))


# ─────────────────────────────────────────────
# Matrice profil × étudiant
# ─────────────────────────────────────────────

@pytest.mark.parametrize("profile, id_etudiant, allowed", MATRIX)
def test_create_stage_according_to_responsibility(call_as, db, profile, id_etudiant, allowed):
    teacher = make_teacher(50, profile, PROFILES[profile])

    r = post_stage(call_as, teacher, id_etudiant)

    if allowed:
        assert r.status_code == 200, f"{profile} devrait pouvoir créer un stage pour {id_etudiant}: {r.text}"
        assert stages_of(db, id_etudiant) == 1
    else:
        assert r.status_code == 403, f"{profile} ne devrait pas pouvoir créer de stage pour {id_etudiant}"
        assert stages_of(db, id_etudiant) == 0


# ─────────────────────────────────────────────
# Cas explicites (lisibles comme spécification)
# ─────────────────────────────────────────────

def test_global_stage_resp_can_create_for_any_student(call_as, db):
    teacher = make_teacher(50, "global", [stage()])
    for id_etu in STUDENTS:
        assert post_stage(call_as, teacher, id_etu).status_code == 200
    assert db.execute("SELECT COUNT(*) FROM LNM_stage").fetchone()[0] == len(STUDENTS)


def test_IDU_stage_resp_can_create_only_for_IDU_students(call_as, db):
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])
    assert post_stage(call_as, teacher, 101).status_code == 200   # IDU3
    assert post_stage(call_as, teacher, 102).status_code == 200   # IDU4
    assert post_stage(call_as, teacher, 201).status_code == 403   # SEA3
    assert post_stage(call_as, teacher, 202).status_code == 403   # SEA4


def test_IDU_3_stage_resp_can_create_only_for_IDU_3_students(call_as, db):
    teacher = make_teacher(50, "idu3", [stage(filiere="IDU", annee="3")])
    assert post_stage(call_as, teacher, 101).status_code == 200   # IDU3
    assert post_stage(call_as, teacher, 102).status_code == 403   # IDU4
    assert post_stage(call_as, teacher, 201).status_code == 403   # SEA3
    assert post_stage(call_as, teacher, 202).status_code == 403   # SEA4


# ─────────────────────────────────────────────
# Refus
# ─────────────────────────────────────────────

@pytest.mark.parametrize("profile", NO_STAGE_PROFILES)
@pytest.mark.parametrize("id_etudiant", STUDENTS)
def test_teacher_without_stage_responsibility_is_denied(call_as, db, profile, id_etudiant):
    teacher = make_teacher(50, profile, NO_STAGE_PROFILES[profile])

    assert post_stage(call_as, teacher, id_etudiant).status_code == 403
    assert stages_of(db, id_etudiant) == 0


def test_scope_uses_real_student_promo_not_request_body(call_as, db):
    """Un responsable IDU ne doit pas contourner le contrôle en déclarant filiere=IDU."""
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])

    r = post_stage(call_as, teacher, 201, filiere="IDU", annee="3", nom_filiere="IDU")

    assert r.status_code == 403
    assert stages_of(db, 201) == 0


def test_unknown_student_is_not_created(call_as, db):
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])

    r = post_stage(call_as, teacher, 999)

    assert r.status_code in (403, 404)
    assert stages_of(db, 999) == 0


def test_student_cannot_create_stage(call_as, db):
    student = User(
        id=101, prenom="e", nom="e", ExplicitSecondaryK="e",
        main_role="etudiant", roles=["connected_user", "etudiant"],
        # même si un objet responsabilité traînait sur l'utilisateur
        responsibilities=[stage()],
    )

    assert post_stage(call_as, student, 101).status_code == 403
    assert stages_of(db, 101) == 0

# ─────────────────────────────────────────────
# Liste des étudiants affectables (GET /etudiants/stage_assignable)
#   Doit renvoyer exactement les étudiants pour lesquels POST /etudiants/{id}/stage passe.
# ─────────────────────────────────────────────

def assignable_ids(call_as, user):
    r = call_as(user, "GET", "/etudiants/stage_assignable")
    return r, sorted(e["id_etudiant"] for e in r.json()) if r.status_code == 200 else None


@pytest.mark.parametrize("profile", list(PROFILES))
def test_assignable_list_matches_responsibility(call_as, db, profile):
    teacher = make_teacher(50, profile, PROFILES[profile])
    expected = sorted(i for i in STUDENTS if is_covered(PROFILES[profile], i))

    r, ids = assignable_ids(call_as, teacher)

    assert r.status_code == 200, r.text
    assert ids == expected


def test_IDU_4_stage_resp_sees_only_IDU_4_students(call_as, db):
    teacher = make_teacher(50, "resp_IDU_4", [stage(filiere="IDU", annee="4")])
    _, ids = assignable_ids(call_as, teacher)
    assert ids == [102]


@pytest.mark.parametrize("profile", list(PROFILES))
def test_every_listed_student_can_really_be_assigned(call_as, db, profile):
    teacher = make_teacher(50, profile, PROFILES[profile])
    _, ids = assignable_ids(call_as, teacher)
    for id_etu in ids:
        assert post_stage(call_as, teacher, id_etu).status_code == 200


@pytest.mark.parametrize("profile", list(NO_STAGE_PROFILES))
def test_assignable_list_denied_without_stage_responsibility(call_as, db, profile):
    teacher = make_teacher(60, profile, NO_STAGE_PROFILES[profile])
    r = call_as(teacher, "GET", "/etudiants/stage_assignable")
    assert r.status_code == 403


def test_assignable_list_all_students_for_responsable_etudes(call_as, db):
    resp = User(
        id=70, prenom="re", nom="re", ExplicitSecondaryK="re",
        main_role="enseignant", roles=["connected_user", "enseignant", "responsable_etudes"],
        responsibilities=[],
    )
    _, ids = assignable_ids(call_as, resp)
    assert ids == sorted(STUDENTS)


def test_assignable_list_empty_for_student(call_as, db):
    student = User(
        id=101, prenom="e", nom="e", ExplicitSecondaryK="e",
        main_role="etudiant", roles=["connected_user", "etudiant"],
        responsibilities=[stage()],
    )
    r, ids = assignable_ids(call_as, student)
    assert r.status_code == 200 and ids == []


# ─────────────────────────────────────────────
# Modification et suppression d'un stage
#   Même périmètre que la création : la filière et l'année RÉELLES de l'étudiant
#   du stage, jamais celles que la requête prétend.
# ─────────────────────────────────────────────

def insert_stage(db, id_etudiant: int) -> int:
    cur = db.execute(
        "INSERT INTO LNM_stage (entreprise, intitule, description, ville, date_debut, date_fin, nature, id_etudiant)"
        " VALUES ('ACME', ?, 'desc', 'Annecy', '2027-04-01', '2027-08-31', 'ingénieur', ?)",
        (f"Stage {id_etudiant}", id_etudiant),
    )
    db.commit()
    return cur.lastrowid


def stage_exists(db, id_stage: int) -> bool:
    return db.execute("SELECT 1 FROM LNM_stage WHERE id_stage = ?", (id_stage,)).fetchone() is not None


def tutor_of(db, id_stage: int):
    return db.execute("SELECT id_enseignant FROM LNM_stage WHERE id_stage = ?", (id_stage,)).fetchone()[0]


@pytest.mark.parametrize("profile, id_etudiant, allowed", MATRIX)
def test_delete_stage_according_to_responsibility(call_as, db, profile, id_etudiant, allowed):
    teacher = make_teacher(50, profile, PROFILES[profile])
    id_stage = insert_stage(db, id_etudiant)

    r = call_as(teacher, "DELETE", f"/etudiants/{id_etudiant}/stages/{id_stage}")

    assert (r.status_code == 200) == allowed, r.text
    assert stage_exists(db, id_stage) != allowed


@pytest.mark.parametrize("profile, id_etudiant, allowed", MATRIX)
def test_update_stage_according_to_responsibility(call_as, db, profile, id_etudiant, allowed):
    teacher = make_teacher(50, profile, PROFILES[profile])
    id_stage = insert_stage(db, id_etudiant)

    r = call_as(teacher, "PATCH", f"/etudiants/{id_etudiant}/stages/{id_stage}",
                json={"id_enseignant": 7})

    assert (r.status_code == 200) == allowed, r.text
    assert tutor_of(db, id_stage) == (7 if allowed else None)


def test_stage_of_another_student_is_untouched_through_an_allowed_student(call_as, db):
    """Le périmètre vaut pour le stage visé, pas pour l'identifiant d'étudiant de l'URL."""
    teacher = make_teacher(50, "resp_IDU_3", [stage(filiere="IDU", annee="3")])
    id_stage_sea = insert_stage(db, 201)

    delete = call_as(teacher, "DELETE", f"/etudiants/101/stages/{id_stage_sea}")
    patch = call_as(teacher, "PATCH", f"/etudiants/101/stages/{id_stage_sea}", json={"id_enseignant": 7})

    assert stage_exists(db, id_stage_sea)
    assert tutor_of(db, id_stage_sea) is None
    assert delete.status_code == 200 and patch.status_code == 200  # aucune ligne ne correspond
