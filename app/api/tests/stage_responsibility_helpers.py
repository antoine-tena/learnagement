"""Fixtures et jeu de données pour les tests de responsabilité « stage »."""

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

FILIERES = {1: "IDU", 2: "SEA"}

PROMOS = {
    10: (1, 3),  # IDU3
    11: (1, 4),  # IDU4
    20: (2, 3),  # SEA3
    21: (2, 4),  # SEA4
}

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
        ville TEXT NOT NULL, pays TEXT, date_debut TEXT NOT NULL, date_fin TEXT NOT NULL,
        nature TEXT NOT NULL, id_etudiant INTEGER NOT NULL, id_enseignant INTEGER,
        UNIQUE (id_etudiant, date_debut));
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
    "resp_stage_IDU_3_et_SEA": [stage(filiere="IDU", annee="3"), stage(filiere="SEA")],
}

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


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_schema())

    def fake_db_request(requester: User | None, request: SQLRequest) -> list[dict[str, Any]]:
        check_access(request=request, user=requester)
        sql = re.sub(r"%\((\w+)\)s", r":\1", request.request)
        cur = conn.execute(sql, request.params or {})
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        conn.commit()
        return rows

    monkeypatch.setattr(student_internship_assignment, "db_request", fake_db_request)
    monkeypatch.setattr("api.dependencies.db_request", fake_db_request)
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
