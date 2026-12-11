"""Annuaire minimal des étudiants (GET /etudiants) et accès à la fiche complète.

L'annuaire ne renvoie que les cinq champs nécessaires : nom, prénom, formation, promo, mail.
La fiche complète (GET /etudiants/{id_etudiant}) reste réservée à l'étudiant lui-même,
au responsable des études et aux enseignants responsables sur leur périmètre.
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
from domains.lnm_etudiant import students_list
from models.request import SQLRequest
from models.user import User

OK = 200
UNAUTHORIZED = 401
FORBIDDEN = 403

ALLOWED_DIRECTORY_FIELDS = frozenset({"nom", "prenom", "formation", "promo", "mail"})

type CallAs = Callable[[User | None, str], Response]


def _schema() -> str:
    return """
    CREATE TABLE LNM_statut (id_statut INTEGER PRIMARY KEY, nom_statut TEXT);
    CREATE TABLE LNM_filiere (
        id_filiere INTEGER PRIMARY KEY,
        nom_filiere TEXT,
        id_responsable INTEGER
    );
    CREATE TABLE LNM_promo (
        id_promo INTEGER PRIMARY KEY,
        id_filiere INTEGER,
        id_statut INTEGER,
        annee INTEGER,
        id_responsable INTEGER
    );
    CREATE TABLE LNM_etudiant (
        id_etudiant INTEGER PRIMARY KEY,
        nom TEXT,
        prenom TEXT,
        mail TEXT,
        password_updated INTEGER,
        id_promo INTEGER
    );
    CREATE TABLE ExplicitSecondaryKs_LNM_etudiant (
        id_etudiant INTEGER PRIMARY KEY,
        ExplicitSecondaryK TEXT
    );
    CREATE TABLE ExplicitSecondaryKs_LNM_promo (
        id_promo INTEGER PRIMARY KEY,
        ExplicitSecondaryK TEXT
    );

    INSERT INTO LNM_statut VALUES (1, 'FI');
    INSERT INTO LNM_filiere VALUES (1, 'IDU', 10), (2, 'SEA', 20);
    INSERT INTO LNM_promo VALUES (10, 1, 1, 3, 11), (11, 1, 1, 4, NULL), (20, 2, 1, 3, 21);
    INSERT INTO LNM_etudiant VALUES
        (101, 'Dupont', 'Alice', 'alice.dupont@etu.univ-smb.fr', 1, 10),
        (102, 'Martin', 'Bob', 'bob.martin@etu.univ-smb.fr', 0, 11),
        (201, 'Durand', 'Chloe', 'chloe.durand@etu.univ-smb.fr', 1, 20);
    INSERT INTO ExplicitSecondaryKs_LNM_etudiant VALUES
        (101, 'Dupont Alice'),
        (102, 'Martin Bob'),
        (201, 'Durand Chloe');
    INSERT INTO ExplicitSecondaryKs_LNM_promo VALUES
        (10, 'IDU3 FI'),
        (11, 'IDU4 FI'),
        (20, 'SEA3 FI');
    """


def make_user(
    id_: int,
    main_role: str,
    *extra_roles: str,
    responsibilities: list[dict[str, Any]] | None = None,
) -> User:
    return User(
        id=id_,
        prenom="Test",
        nom="User",
        ExplicitSecondaryK=f"user{id_}",
        main_role=main_role,
        roles=["connected_user", main_role, *extra_roles],
        responsibilities=responsibilities or [],
    )


@pytest.fixture
def call_as(monkeypatch: pytest.MonkeyPatch) -> Iterator[CallAs]:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_schema())

    def fake_db_request(requester: User | None, request: SQLRequest) -> list[dict[str, Any]]:
        check_access(request=request, user=requester)
        sql = re.sub(r"%\((\w+)\)s", r":\1", request.request)
        return [dict(row) for row in conn.execute(sql, request.params or {}).fetchall()]

    monkeypatch.setattr(students_list, "db_request", fake_db_request)
    monkeypatch.setattr("api.dependencies.db_request", fake_db_request)

    app = FastAPI()
    app.include_router(students_list.router)
    client = TestClient(app, raise_server_exceptions=False)

    def _call(user: User | None, url: str) -> Response:
        if user is None:
            app.dependency_overrides.clear()
        else:
            app.dependency_overrides[get_current_active_user] = lambda: user
        response: Response = client.get(url)
        return response

    yield _call
    conn.close()


def test_student_directory_returns_only_five_allowed_fields(call_as: CallAs) -> None:
    student = make_user(101, "etudiant")

    response = call_as(student, "/etudiants")

    assert response.status_code == OK, response.text
    rows = response.json()
    assert len(rows) == 3
    for row in rows:
        extra_fields = set(row.keys()) - ALLOWED_DIRECTORY_FIELDS
        missing_fields = ALLOWED_DIRECTORY_FIELDS - set(row.keys())
        assert not extra_fields, f"Champs hors annuaire exposés : {sorted(extra_fields)}"
        assert not missing_fields, f"Champs d'annuaire manquants : {sorted(missing_fields)}"
        assert set(row.keys()) == ALLOWED_DIRECTORY_FIELDS


@pytest.mark.parametrize("url", ["/etudiants", "/etudiants/101"])
def test_unauthenticated_request_is_rejected_with_401(call_as: CallAs, url: str) -> None:
    response = call_as(None, url)

    assert response.status_code == UNAUTHORIZED


def test_student_can_read_own_full_record(call_as: CallAs) -> None:
    student = make_user(101, "etudiant")

    response = call_as(student, "/etudiants/101")

    assert response.status_code == OK, response.text
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["id_etudiant"] == 101
    assert rows[0]["nom_filiere"] == "IDU"
    assert rows[0]["nom_statut"] == "FI"


def test_student_cannot_read_other_student_full_record(call_as: CallAs) -> None:
    student = make_user(101, "etudiant")

    response = call_as(student, "/etudiants/102")

    assert response.status_code == FORBIDDEN


@pytest.mark.parametrize(
    ("teacher", "student_id", "expected_status"),
    [
        # Responsable de filière via user.responsibilities (toutes années IDU)
        (
            make_user(
                99,
                "enseignant",
                responsibilities=[{"type_objet": "filiere", "dimensions": {"filiere": "IDU"}}],
            ),
            101,
            OK,
        ),
        (
            make_user(
                99,
                "enseignant",
                responsibilities=[{"type_objet": "filiere", "dimensions": {"filiere": "IDU"}}],
            ),
            201,
            FORBIDDEN,
        ),
        # Responsable de stage sur IDU3 uniquement
        (
            make_user(
                99,
                "enseignant",
                responsibilities=[
                    {"type_objet": "stage", "dimensions": {"filiere": "IDU", "annee": "3"}}
                ],
            ),
            101,
            OK,
        ),
        (
            make_user(
                99,
                "enseignant",
                responsibilities=[
                    {"type_objet": "stage", "dimensions": {"filiere": "IDU", "annee": "3"}}
                ],
            ),
            102,
            FORBIDDEN,
        ),
        # Responsable de filière en base (LNM_filiere.id_responsable = 10 pour IDU)
        (make_user(10, "enseignant"), 101, OK),
        (make_user(10, "enseignant"), 102, OK),
        (make_user(10, "enseignant"), 201, FORBIDDEN),
        # Responsable de promo en base (LNM_promo.id_responsable = 11 pour IDU3)
        (make_user(11, "enseignant"), 101, OK),
        (make_user(11, "enseignant"), 102, FORBIDDEN),
        # Enseignant sans responsabilité sur cet étudiant
        (make_user(50, "enseignant"), 101, FORBIDDEN),
        # Responsable des études (administratif)
        (make_user(1, "administratif", "responsable_etudes"), 201, OK),
    ],
)
def test_full_record_access_by_scope(
    call_as: CallAs,
    teacher: User,
    student_id: int,
    expected_status: int,
) -> None:
    response = call_as(teacher, f"/etudiants/{student_id}")

    assert response.status_code == expected_status, response.text
    if expected_status == OK:
        rows = response.json()
        assert len(rows) == 1
        assert rows[0]["id_etudiant"] == student_id
