"""Les routes des notes gardent le décimal de la base et rendent un nombre JSON."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection

import domains.lnm_evaluation as evaluation_package
from api.dependencies import Rows, get_current_active_user
from app import app
from models.request import SQLRequest
from models.user import User

TEACHER = User(
    id=1,
    prenom="Ada",
    nom="Fictive",
    ExplicitSecondaryK="ada.fictive",
    main_role="enseignant",
    roles=["connected_user", "enseignant"],
    responsibilities=[],
)


@pytest.mark.parametrize(
    ("url", "stored_grade", "served_grade"),
    [
        ("/evaluations/classical/etudiants/1", Decimal("12.50"), 12.5),
        ("/evaluations/classical/modules/1", Decimal("12.50"), 12.5),
        ("/evaluations/classical/enseignants/1", Decimal("12.50"), 12.5),
    ],
)
def test_grade_routes_never_turn_a_grade_into_a_database_float(
    monkeypatch: pytest.MonkeyPatch, url: str, stored_grade: Decimal, served_grade: float
) -> None:
    queries: list[str] = []

    def read_grades(user: User | None, request: SQLRequest, conn: Connection | None = None) -> Rows:
        queries.append(request.request.upper())
        return [{"evaluation": stored_grade}]

    monkeypatch.setattr(evaluation_package, "db_request", read_grades)
    monkeypatch.setitem(app.dependency_overrides, get_current_active_user, lambda: TEACHER)

    response = TestClient(app).get(url)

    assert response.json() == [{"evaluation": served_grade}]
    assert not any(float_type in queries[0] for float_type in ("FLOAT", "DOUBLE", "REAL"))


def test_module_averages_never_turn_a_grade_into_a_database_float(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queries: list[str] = []
    rows = [
        {
            "id_etudiant": 1,
            "id_module": 1,
            "evaluation": Decimal(grade),
            "coefficient": None,
            "is_coefficient_missing": 1,
        }
        for grade in ("12.50", "13.00")
    ]

    def read_grades(user: User | None, request: SQLRequest, conn: Connection | None = None) -> Rows:
        queries.append(request.request.upper())
        return rows

    monkeypatch.setattr(evaluation_package, "db_request", read_grades)
    monkeypatch.setitem(app.dependency_overrides, get_current_active_user, lambda: TEACHER)

    response = TestClient(app).get("/evaluations/classical/modules/1/average")

    assert response.json() == [{"evaluation": 12.75, "is_weighted": False}]
    assert not any(float_type in queries[0] for float_type in ("FLOAT", "DOUBLE", "REAL"))


def test_teacher_grades_name_each_student_by_number(monkeypatch: pytest.MonkeyPatch) -> None:
    """Deux homonymes ne se distinguent que par ce numéro."""
    queries: list[str] = []

    def read_grades(user: User | None, request: SQLRequest, conn: Connection | None = None) -> Rows:
        queries.append(request.request)
        return []

    monkeypatch.setattr(evaluation_package, "db_request", read_grades)
    monkeypatch.setitem(app.dependency_overrides, get_current_active_user, lambda: TEACHER)

    TestClient(app).get("/evaluations/classical/enseignants/1")

    assert 'ETU_classical_evaluation.id_etudiant AS "id_etudiant"' in queries[0]
