"""Saisie des coefficients : qui peut, ce qui est refusé, ce que la moyenne devient."""

import pytest
from fastapi.testclient import TestClient

from models.user import User
from tests.grades_clients import ALICE, OTHER_TEACHER, RESPONSIBLE, STAFF, client_of
from tests.grades_database import GradesDatabase, grades

__all__ = ["grades"]

ASSESSMENT_URL = "/modules/1/assessments/coefficient"
MODULE_URL = "/modules/1/learning-units/1/coefficient"
ASSESSMENTS_URL = "/evaluations/classical/enseignants/7/assessments"


def _set_assessment(client: TestClient, day: int, coefficient: str | None) -> int:
    body = {
        "id_evaluation_type": 1,
        "date": f"2026-10-0{day}T10:00:00",
        "coefficient": coefficient,
    }
    response = client.patch(ASSESSMENT_URL, json=body)
    return int(response.status_code)


def _module_average(client: TestClient) -> dict[str, object]:
    [module] = client.get("/evaluations/classical/enseignants/7/averages").json()
    return {key: module[key] for key in ("evaluation", "is_weighted")}


def test_the_responsible_teacher_sets_replaces_and_removes_coefficients(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "10")
    grades.grade(101, 2, "16")
    client = client_of(monkeypatch, RESPONSIBLE)

    assert [_set_assessment(client, 1, "1"), _set_assessment(client, 2, "3")] == [200, 200]
    assert _set_assessment(client, 2, "2") == 200
    assert _module_average(client) == {"evaluation": 14.0, "is_weighted": True}
    assert [row["coefficient"] for row in client.get(ASSESSMENTS_URL).json()] == [1, 2]

    assert _set_assessment(client, 2, None) == 200
    assert _module_average(client) == {"evaluation": 13.0, "is_weighted": False}


@pytest.mark.parametrize("coefficient", ["0", "-1", "1.555", "1000", "abc"])
def test_a_coefficient_that_is_not_strictly_positive_is_refused(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase, coefficient: str
) -> None:
    grades.grade(101, 1, "10")
    client = client_of(monkeypatch, RESPONSIBLE)

    assert _set_assessment(client, 1, coefficient) == 422
    assert client.patch(MODULE_URL, json={"coefficient": coefficient}).status_code == 422


def test_an_unknown_assessment_or_module_link_is_not_found(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    assert _set_assessment(client_of(monkeypatch, RESPONSIBLE), 4, "1") == 404
    of_staff = client_of(monkeypatch, STAFF)
    body = {"coefficient": "2"}
    unknown = of_staff.patch("/modules/1/learning-units/9/coefficient", json=body)
    assert unknown.status_code == 404


@pytest.mark.parametrize("user", [ALICE, OTHER_TEACHER], ids=["student", "other teacher"])
def test_only_the_module_responsible_sets_an_assessment_coefficient(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase, user: User
) -> None:
    grades.grade(101, 1, "10")

    assert _set_assessment(client_of(monkeypatch, user), 1, "2") == 403


def test_staff_set_the_coefficient_of_a_module_in_a_learning_unit(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    body = {"coefficient": "1.5"}
    teacher = client_of(monkeypatch, RESPONSIBLE)
    assert teacher.patch(MODULE_URL, json=body).status_code == 403

    client = client_of(monkeypatch, STAFF)
    assert client.patch(MODULE_URL, json=body).status_code == 200
    served = client.get("/learning-units/module-coefficients").json()

    assert [(row["id_module"], row["coefficient"]) for row in served] == [(1, 1.5), (2, None)]
