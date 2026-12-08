"""
Lecture de la maquette d'une filière (GET /filieres/{nom_filiere}/maquette),
utilisée par la page Dash de comparaison avec un fichier JSON.

Règle attendue :
    rôle « responsable_etudes »                     → toute filière
    responsabilité filiere {}                       → toute filière (joker)
    responsabilité filiere {filiere: IDU}           → IDU uniquement
    responsabilité filiere {filiere: IDU, annee: 3} → refusé (ne couvre pas toute la filière)
    autre responsabilité (stage IDU…)               → refusé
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
from domains import maquette_module
from models.request import SQLRequest
from models.user import User

OK = 200
FORBIDDEN = 403


def _schema() -> str:
    return """
    CREATE TABLE LNM_filiere (id_filiere INTEGER PRIMARY KEY, nom_filiere TEXT);
    CREATE TABLE LNM_statut  (id_statut INTEGER PRIMARY KEY, nom_statut TEXT);
    CREATE TABLE LNM_promo   (id_promo INTEGER PRIMARY KEY, id_filiere INTEGER, id_statut INTEGER,
                              annee INTEGER, site TEXT, parcour TEXT);
    CREATE TABLE MAQUETTE_learning_unit (id_learning_unit INTEGER PRIMARY KEY,
                              learning_unit_code TEXT, learning_unit_name TEXT, id_promo INTEGER);
    CREATE TABLE MAQUETTE_module (id_module INTEGER PRIMARY KEY, code_module TEXT, nom TEXT,
                              id_semestre INTEGER, hCM REAL, hTD REAL, hTP REAL);
    CREATE TABLE MAQUETTE_module_as_learning_unit (id_module INTEGER, id_learning_unit INTEGER);

    INSERT INTO LNM_filiere VALUES (1, 'IDU'), (2, 'SEA');
    INSERT INTO LNM_statut  VALUES (1, 'FISE'), (2, 'FISA');
    INSERT INTO LNM_promo   VALUES (10, 1, 1, 3, 'Annecy', NULL), (20, 2, 1, 3, 'Annecy', NULL);
    INSERT INTO MAQUETTE_learning_unit VALUES (100, 'UE503', 'Sciences IDU1', 10),
                                              (200, 'UE503', 'Sciences SEA1', 20);
    INSERT INTO MAQUETTE_module VALUES (1, 'INFO532_IDU', 'Graphes et Récursivité', 5, 12, 12, 16),
                                       (2, 'INFO501_SEA', 'Info SEA', 5, 10, NULL, 10);
    INSERT INTO MAQUETTE_module_as_learning_unit VALUES (1, 100), (2, 200);
    """


def user(
    main_role: str = "enseignant",
    roles: tuple[str, ...] = (),
    responsibilities: tuple[dict[str, Any], ...] = (),
) -> User:
    return User(
        id=50,
        prenom="x",
        nom="x",
        ExplicitSecondaryK="x",
        main_role=main_role,
        roles=["connected_user", main_role, *roles],
        responsibilities=list(responsibilities),
    )


def filiere(**dims: str) -> dict[str, Any]:
    return {"type_objet": "filiere", "dimensions": dims}


type CallAs = Callable[[User, str], Response]


@pytest.fixture
def call_as(monkeypatch: pytest.MonkeyPatch) -> Iterator[CallAs]:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_schema())

    def fake_db_request(requester: User | None, request: SQLRequest) -> list[dict[str, Any]]:
        check_access(request=request, user=requester)  # vraie règle d'accès
        sql = re.sub(r"%\((\w+)\)s", r":\1", request.request)
        return [dict(r) for r in conn.execute(sql, request.params or {}).fetchall()]

    monkeypatch.setattr(maquette_module, "db_request", fake_db_request)
    app = FastAPI()
    app.include_router(maquette_module.router)
    client = TestClient(app, raise_server_exceptions=False)

    def _call(u: User, nom_filiere: str) -> Response:
        app.dependency_overrides[get_current_active_user] = lambda: u
        response: Response = client.get(f"/filieres/{nom_filiere}/maquette")
        return response

    yield _call
    conn.close()


@pytest.mark.parametrize(
    ("profile", "filiere_name", "allowed"),
    [
        (user("administratif", roles=("responsable_etudes",)), "IDU", True),
        (user("administratif", roles=("responsable_etudes",)), "SEA", True),
        (user(responsibilities=(filiere(),)), "SEA", True),
        (user(responsibilities=({"type_objet": "all", "dimensions": {}},)), "IDU", True),
        (user(responsibilities=(filiere(filiere="IDU"),)), "IDU", True),
        (user(responsibilities=(filiere(filiere="IDU"),)), "SEA", False),
        (user(responsibilities=(filiere(filiere="IDU", annee="3"),)), "IDU", False),
        (
            user(responsibilities=({"type_objet": "stage", "dimensions": {"filiere": "IDU"}},)),
            "IDU",
            False,
        ),
        (user(), "IDU", False),
        (user("etudiant"), "IDU", False),
    ],
)
def test_access(call_as: CallAs, profile: User, filiere_name: str, allowed: bool) -> None:
    r = call_as(profile, filiere_name)
    assert r.status_code == (OK if allowed else FORBIDDEN), r.text


def test_content_is_restricted_to_requested_filiere(call_as: CallAs) -> None:
    r = call_as(user(responsibilities=(filiere(filiere="IDU"),)), "IDU")
    rows = r.json()
    assert [row["code_module"] for row in rows] == ["INFO532_IDU"]
    assert rows[0]["ue_code"] == "UE503"
    assert (rows[0]["statut"], rows[0]["annee"], rows[0]["hTP"]) == ("FISE", 3, 16)
