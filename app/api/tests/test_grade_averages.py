"""Moyennes des notes : états sans note, coefficients des évaluations et des modules."""

from decimal import Decimal

import pytest

from domains.lnm_evaluation.averages import compute_average
from tests.grades_clients import ALICE, RESPONSIBLE, client_of
from tests.grades_database import GradesDatabase, grades

__all__ = ["grades"]

MODULE_AVERAGE_URL = "/evaluations/classical/modules/1/average"
ALICE_AVERAGES_URL = "/evaluations/classical/etudiants/101/averages"


def _alice_averages(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[dict[str, object]]]:
    served: dict[str, list[dict[str, object]]] = (
        client_of(monkeypatch, ALICE).get(ALICE_AVERAGES_URL).json()
    )
    return served


def test_an_excused_absence_is_not_a_zero(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "12")
    grades.grade(101, 2, "16")
    grades.grade(101, 3, None, "excused_absence")

    [module] = _alice_averages(monkeypatch)["modules"]

    assert module["evaluation"] == 14


@pytest.mark.parametrize("status", ["unexcused_absence", "exempted"])
def test_a_student_without_any_grade_has_no_average(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase, status: str
) -> None:
    grades.grade(101, 1, None, status)

    assert _alice_averages(monkeypatch) == {"modules": [], "learning_units": []}
    assert client_of(monkeypatch, ALICE).get(MODULE_AVERAGE_URL).json() == []


def test_a_graded_zero_counts(monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase) -> None:
    grades.grade(101, 1, "0")
    grades.grade(101, 2, "16")

    [module] = _alice_averages(monkeypatch)["modules"]

    assert module["evaluation"] == 8


def test_coefficients_weigh_the_module_average(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "10")
    grades.grade(101, 2, "16")
    grades.assessment_coefficient(1, "1")
    grades.assessment_coefficient(2, "2")

    served = client_of(monkeypatch, ALICE).get(MODULE_AVERAGE_URL).json()

    assert served == [{"evaluation": 14.0, "is_weighted": True}]


def test_without_coefficient_the_average_is_simple_and_says_so(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "10")
    grades.grade(101, 2, "16")

    served = client_of(monkeypatch, ALICE).get(MODULE_AVERAGE_URL).json()

    assert served == [{"evaluation": 13.0, "is_weighted": False}]


def test_one_missing_coefficient_leaves_the_whole_module_unweighted(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "10")
    grades.grade(101, 2, "16")
    grades.grade(102, 3, "9")
    grades.assessment_coefficient(1, "1")
    grades.assessment_coefficient(2, "2")

    served = client_of(monkeypatch, ALICE).get(MODULE_AVERAGE_URL).json()

    assert served == [
        {"evaluation": 13.0, "is_weighted": False},
        {"evaluation": 9.0, "is_weighted": False},
    ]


@pytest.mark.parametrize(
    ("coefficients", "average", "is_weighted"),
    [({1: "1", 2: "2"}, 14, True), ({1: "1"}, 13, False), ({}, 13, False)],
)
def test_module_coefficients_weigh_the_learning_unit(
    monkeypatch: pytest.MonkeyPatch,
    grades: GradesDatabase,
    coefficients: dict[int, str],
    average: int,
    is_weighted: bool,
) -> None:
    grades.grade(101, 1, "10", module=1)
    grades.grade(101, 2, "16", module=2)
    for module, coefficient in coefficients.items():
        grades.module_coefficient(module, coefficient)

    [unit] = _alice_averages(monkeypatch)["learning_units"]

    assert (unit["evaluation"], unit["is_weighted"]) == (average, is_weighted)
    assert unit["has_unweighted_module"] is True


def test_averages_stay_exact_in_decimal() -> None:
    average = compute_average([(Decimal("0.10"), Decimal(1)), (Decimal("0.20"), Decimal(1))])

    assert average.value == Decimal("0.150000")


def test_module_grades_only_list_graded_assessments_and_students_see_their_status(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "12")
    grades.grade(101, 2, None, "excused_absence")
    client = client_of(monkeypatch, ALICE)

    of_module = client.get("/evaluations/classical/modules/1").json()
    own = client.get("/evaluations/classical/etudiants/101").json()

    assert [row["evaluation"] for row in of_module] == [12]
    assert [(row["assessment_status"], row["evaluation"]) for row in own] == [
        ("graded", 12),
        ("excused_absence", None),
    ]


def test_the_teacher_reads_one_average_per_student_of_their_modules(
    monkeypatch: pytest.MonkeyPatch, grades: GradesDatabase
) -> None:
    grades.grade(101, 1, "12")
    grades.grade(102, 1, None, "exempted")

    served = client_of(monkeypatch, RESPONSIBLE).get(
        "/evaluations/classical/enseignants/7/averages"
    )

    assert served.json() == [
        {
            "id_etudiant": 101,
            "etudiant": "Fictif Alice",
            "promo": "IDU_2027_FISE",
            "nom": "Bases",
            "evaluation": 12.0,
            "is_weighted": False,
        }
    ]
