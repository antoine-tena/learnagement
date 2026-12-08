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
Modifier ou retirer un stage suit la même règle, sur l'étudiant du stage en base.

Pour ajouter un cas : ajouter un profil dans PROFILES et/ou un étudiant dans
STUDENTS ; la matrice de tests est générée à partir de la règle ci-dessus.
"""

import re
import sqlite3
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from access_control.checker import check_access
from api.dependencies import get_current_active_user
from domains import lnm_etudiant
from domains.lnm_etudiant import student_internship_assignment
from models.request import SQLRequest
from models.user import User

OK = 200
FORBIDDEN = 403
NOT_FOUND = 404

type CallAs = Callable[..., Response]

# ─────────────────────────────────────────────
# Jeu de données
# ─────────────────────────────────────────────

FILIERES = {1: "IDU", 2: "SEA"}

# id_promo: (id_filiere, annee)
PROMOS = {
    10: (1, 3),  # IDU3
    11: (1, 4),  # IDU4
    20: (2, 3),  # SEA3
    21: (2, 4),  # SEA4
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
        entreprise TEXT NOT NULL, `intitulé` TEXT NOT NULL, description TEXT NOT NULL,
        ville TEXT NOT NULL, date_debut TEXT NOT NULL, date_fin TEXT NOT NULL,
        nature TEXT NOT NULL, id_etudiant INTEGER NOT NULL, id_enseignant INTEGER,
        UNIQUE (entreprise, `intitulé`));
    """
    sql += "".join(f"INSERT INTO LNM_filiere VALUES ({i}, '{n}');\n" for i, n in FILIERES.items())
    sql += "".join(
        f"INSERT INTO LNM_promo VALUES ({i}, {f}, {a});\n" for i, (f, a) in PROMOS.items()
    )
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


def make_teacher(id_: int, name: str, responsibilities: list[dict[str, Any]]) -> User:
    return User(
        id=id_,
        prenom=name,
        nom=name,
        ExplicitSecondaryK=name,
        main_role="enseignant",
        roles=["connected_user", "enseignant", name],
        responsibilities=responsibilities,
    )


def stage(**dims: str) -> dict[str, Any]:
    return {"type_objet": "stage", "dimensions": dims}


PROFILES = {
    "resp_stage_global": [stage()],
    "resp_stage_IDU": [stage(filiere="IDU")],
    "resp_stage_IDU_3": [stage(filiere="IDU", annee="3")],
    "resp_stage_IDU_4": [stage(filiere="IDU", annee="4")],
    "resp_stage_SEA_4": [stage(filiere="SEA", annee="4")],
    "resp_stage_annee_4": [stage(annee="4")],
    # plusieurs responsabilités : union des périmètres
    "resp_stage_IDU_3_et_SEA": [stage(filiere="IDU", annee="3"), stage(filiere="SEA")],
}

# Profils qui ne doivent jamais pouvoir créer de stage
NO_STAGE_PROFILES = {
    "sans_responsabilite": [],
    "resp_autre_objet_IDU": [{"type_objet": "module", "dimensions": {"filiere": "IDU"}}],
}


def is_covered(responsibilities: list[dict[str, Any]], id_etudiant: int) -> bool:
    """Oracle = spécification : une des responsabilités stage couvre l'étudiant."""
    scope = student_scope(id_etudiant)
    return any(
        r["type_objet"] in ("stage", "all")
        and all(scope.get(dim) == val for dim, val in r["dimensions"].items())
        for r in responsibilities
    )


MATRIX = [
    pytest.param(
        profile,
        id_etu,
        is_covered(resps, id_etu),
        id=f"{profile}-{STUDENTS[id_etu][0].replace(' ', '_')}",
    )
    for profile, resps in PROFILES.items()
    for id_etu in STUDENTS
]


# ─────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:", check_same_thread=False)  # TestClient = autre thread
    conn.row_factory = sqlite3.Row
    conn.executescript(_schema())

    def fake_db_request(requester: User | None, request: SQLRequest) -> list[dict[str, Any]]:
        check_access(request=request, user=requester)  # vraie règle d'accès
        sql = re.sub(r"%\((\w+)\)s", r":\1", request.request)  # pyformat → nommé
        cur = conn.execute(sql, request.params or {})
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        conn.commit()
        return rows

    monkeypatch.setattr(student_internship_assignment, "db_request", fake_db_request)
    monkeypatch.setattr("api.dependencies.db_request", fake_db_request)  # pour les prédicats
    yield conn
    conn.close()


@pytest.fixture
def call_as(db: sqlite3.Connection) -> CallAs:
    app = FastAPI()
    app.include_router(lnm_etudiant.router)
    client = TestClient(app, raise_server_exceptions=False)

    def _call(user: User, method: str, url: str, json: dict[str, Any] | None = None) -> Response:
        app.dependency_overrides[get_current_active_user] = lambda: user
        response: Response = client.request(method, url, json=json)
        return response

    return _call


def stage_body(id_etudiant: int, **extra: str) -> dict[str, str]:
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


def stages_of(db: sqlite3.Connection, id_etudiant: int) -> int:
    row = db.execute("SELECT COUNT(*) FROM LNM_stage WHERE id_etudiant = ?", (id_etudiant,))
    return int(row.fetchone()[0])


def post_stage(call_as: CallAs, user: User, id_etudiant: int, **extra: str) -> Response:
    return call_as(
        user, "POST", f"/etudiants/{id_etudiant}/stage", json=stage_body(id_etudiant, **extra)
    )


# ─────────────────────────────────────────────
# Matrice profil et étudiant
# ─────────────────────────────────────────────


@pytest.mark.parametrize(("profile", "id_etudiant", "allowed"), MATRIX)
def test_create_stage_according_to_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int, allowed: bool
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])

    r = post_stage(call_as, teacher, id_etudiant)

    if allowed:
        assert r.status_code == OK, f"{profile} devrait pouvoir créer un stage: {r.text}"
        assert stages_of(db, id_etudiant) == 1
    else:
        assert r.status_code == FORBIDDEN, f"{profile} ne devrait pas pouvoir créer de stage"
        assert stages_of(db, id_etudiant) == 0


# ─────────────────────────────────────────────
# Cas explicites (lisibles comme spécification)
# ─────────────────────────────────────────────


def test_global_stage_resp_can_create_for_any_student(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "global", [stage()])
    for id_etu in STUDENTS:
        assert post_stage(call_as, teacher, id_etu).status_code == OK
    assert db.execute("SELECT COUNT(*) FROM LNM_stage").fetchone()[0] == len(STUDENTS)


def test_idu_stage_resp_can_create_only_for_idu_students(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])
    assert post_stage(call_as, teacher, 101).status_code == OK  # IDU3
    assert post_stage(call_as, teacher, 102).status_code == OK  # IDU4
    assert post_stage(call_as, teacher, 201).status_code == FORBIDDEN  # SEA3
    assert post_stage(call_as, teacher, 202).status_code == FORBIDDEN  # SEA4


def test_idu_3_stage_resp_can_create_only_for_idu_3_students(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "idu3", [stage(filiere="IDU", annee="3")])
    assert post_stage(call_as, teacher, 101).status_code == OK  # IDU3
    assert post_stage(call_as, teacher, 102).status_code == FORBIDDEN  # IDU4
    assert post_stage(call_as, teacher, 201).status_code == FORBIDDEN  # SEA3
    assert post_stage(call_as, teacher, 202).status_code == FORBIDDEN  # SEA4


# ─────────────────────────────────────────────
# Refus
# ─────────────────────────────────────────────


@pytest.mark.parametrize("profile", NO_STAGE_PROFILES)
@pytest.mark.parametrize("id_etudiant", STUDENTS)
def test_teacher_without_stage_responsibility_is_denied(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int
) -> None:
    teacher = make_teacher(50, profile, NO_STAGE_PROFILES[profile])

    assert post_stage(call_as, teacher, id_etudiant).status_code == FORBIDDEN
    assert stages_of(db, id_etudiant) == 0


def test_scope_uses_real_student_promo_not_request_body(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    """Un responsable IDU ne doit pas contourner le contrôle en déclarant filiere=IDU."""
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])

    r = post_stage(call_as, teacher, 201, filiere="IDU", annee="3", nom_filiere="IDU")

    assert r.status_code == FORBIDDEN
    assert stages_of(db, 201) == 0


def test_unknown_student_is_not_created(call_as: CallAs, db: sqlite3.Connection) -> None:
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])

    r = post_stage(call_as, teacher, 999)

    assert r.status_code in (FORBIDDEN, NOT_FOUND)
    assert stages_of(db, 999) == 0


def test_student_cannot_create_stage(call_as: CallAs, db: sqlite3.Connection) -> None:
    student = User(
        id=101,
        prenom="e",
        nom="e",
        ExplicitSecondaryK="e",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        # même si un objet responsabilité traînait sur l'utilisateur
        responsibilities=[stage()],
    )

    assert post_stage(call_as, student, 101).status_code == FORBIDDEN
    assert stages_of(db, 101) == 0


# ─────────────────────────────────────────────
# Liste des étudiants affectables (GET /etudiants/stage_assignable)
#   Doit renvoyer exactement les étudiants pour lesquels POST /etudiants/{id}/stage passe.
# ─────────────────────────────────────────────


def assignable_ids(call_as: CallAs, user: User) -> tuple[Response, list[int] | None]:
    r = call_as(user, "GET", "/etudiants/stage_assignable")
    ids = sorted(e["id_etudiant"] for e in r.json()) if r.status_code == OK else None
    return r, ids


@pytest.mark.parametrize("profile", list(PROFILES))
def test_assignable_list_matches_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    expected = sorted(i for i in STUDENTS if is_covered(PROFILES[profile], i))

    r, ids = assignable_ids(call_as, teacher)

    assert r.status_code == OK, r.text
    assert ids == expected


def test_idu_4_stage_resp_sees_only_idu_4_students(call_as: CallAs, db: sqlite3.Connection) -> None:
    teacher = make_teacher(50, "resp_IDU_4", [stage(filiere="IDU", annee="4")])
    _, ids = assignable_ids(call_as, teacher)
    assert ids == [102]


@pytest.mark.parametrize("profile", list(PROFILES))
def test_every_listed_student_can_really_be_assigned(
    call_as: CallAs, db: sqlite3.Connection, profile: str
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    _, ids = assignable_ids(call_as, teacher)
    for id_etu in ids or []:
        assert post_stage(call_as, teacher, id_etu).status_code == OK


@pytest.mark.parametrize("profile", list(NO_STAGE_PROFILES))
def test_assignable_list_denied_without_stage_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str
) -> None:
    teacher = make_teacher(60, profile, NO_STAGE_PROFILES[profile])
    r = call_as(teacher, "GET", "/etudiants/stage_assignable")
    assert r.status_code == FORBIDDEN


def test_assignable_list_all_students_for_responsable_etudes(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    resp = User(
        id=70,
        prenom="re",
        nom="re",
        ExplicitSecondaryK="re",
        main_role="enseignant",
        roles=["connected_user", "enseignant", "responsable_etudes"],
        responsibilities=[],
    )
    _, ids = assignable_ids(call_as, resp)
    assert ids == sorted(STUDENTS)


def test_assignable_list_empty_for_student(call_as: CallAs, db: sqlite3.Connection) -> None:
    student = User(
        id=101,
        prenom="e",
        nom="e",
        ExplicitSecondaryK="e",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        responsibilities=[stage()],
    )
    r, ids = assignable_ids(call_as, student)
    assert r.status_code == OK and ids == []


# ─────────────────────────────────────────────
# Changer le tuteur d'un stage, le retirer : même périmètre que la création,
# évalué sur l'étudiant du stage en base (jamais sur l'étudiant écrit dans l'adresse).
# ─────────────────────────────────────────────


def insert_stage(db: sqlite3.Connection, id_etudiant: int) -> int:
    cursor = db.execute(
        "INSERT INTO LNM_stage (entreprise, `intitulé`, description, ville, date_debut, date_fin,"
        " nature, id_etudiant) VALUES ('ACME', ?, 'd', 'Annecy', '2027-04-01', '2027-08-31',"
        " 'ingénieur', ?)",
        (f"Stage {id_etudiant}", id_etudiant),
    )
    db.commit()
    return int(cursor.lastrowid or 0)


def teacher_of(db: sqlite3.Connection, id_stage: int) -> int | None:
    row = db.execute("SELECT id_enseignant FROM LNM_stage WHERE id_stage = ?", (id_stage,))
    return row.fetchone()[0]  # type: ignore[no-any-return]


@pytest.mark.parametrize(("profile", "id_etudiant", "allowed"), MATRIX)
def test_delete_stage_according_to_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int, allowed: bool
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    id_stage = insert_stage(db, id_etudiant)

    r = call_as(teacher, "DELETE", f"/etudiants/{id_etudiant}/stages/{id_stage}")

    assert r.status_code == (OK if allowed else FORBIDDEN)
    assert stages_of(db, id_etudiant) == (0 if allowed else 1)


@pytest.mark.parametrize(("profile", "id_etudiant", "allowed"), MATRIX)
def test_patch_stage_teacher_according_to_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int, allowed: bool
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    id_stage = insert_stage(db, id_etudiant)

    r = call_as(
        teacher,
        "PATCH",
        f"/etudiants/{id_etudiant}/stages/{id_stage}",
        json={"id_enseignant": 9},
    )

    assert r.status_code == (OK if allowed else FORBIDDEN)
    assert teacher_of(db, id_stage) == (9 if allowed else None)


def test_the_student_in_the_url_does_not_widen_the_scope(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    """Un responsable IDU ne retire pas le stage d'un étudiant SEA en écrivant un étudiant IDU."""
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])
    id_stage = insert_stage(db, 201)  # SEA3

    r = call_as(teacher, "DELETE", f"/etudiants/101/stages/{id_stage}")

    assert r.status_code == FORBIDDEN
    assert stages_of(db, 201) == 1


def test_unknown_stage_is_refused_to_a_teacher_but_not_to_the_study_manager(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "global", [stage()])
    manager = User(
        id=70,
        prenom="re",
        nom="re",
        ExplicitSecondaryK="re",
        main_role="administratif",
        roles=["connected_user", "administratif", "responsable_etudes"],
    )

    assert call_as(teacher, "DELETE", "/etudiants/101/stages/999").status_code == FORBIDDEN
    assert call_as(manager, "DELETE", "/etudiants/101/stages/999").status_code == OK


def test_study_manager_creates_for_any_student(call_as: CallAs, db: sqlite3.Connection) -> None:
    manager = User(
        id=70,
        prenom="re",
        nom="re",
        ExplicitSecondaryK="re",
        main_role="administratif",
        roles=["connected_user", "administratif", "responsable_etudes"],
    )
    for id_etu in STUDENTS:
        assert post_stage(call_as, manager, id_etu, id_enseignant="9").status_code == OK
    assert teacher_of(db, 1) == 9
