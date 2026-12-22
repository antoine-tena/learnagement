"""L'état d'une évaluation et les coefficients (`V0.5.7`), sur une base MySQL 8.4 jetable."""

from collections.abc import Iterator

import pytest

from launcher import personal_data
from launcher.tests.test_grades_mysql import ADD_GRADE
from launcher.tests.throwaway_mysql import ThrowawayDatabase, database_migrated_to, needs_mysql

pytestmark = needs_mysql
VERSION_BEFORE_STATUS = "0.5.5"
STATUSES_AND_GRADES = (
    "SELECT `id_etudiant`, `assessment_status`, COALESCE(`evaluation`, 'vide') "
    "FROM `ETU_classical_evaluation` ORDER BY 1"
)
ADD_ASSESSMENT = (
    "INSERT INTO `ETU_classical_evaluation` "
    "(`id_etudiant`, `id_evaluation_type`, `assessment_status`, `evaluation`, `date`, `id_module`) "
    "VALUES ({student}, 1, '{status}', {grade}, '2026-10-01 10:00:00', 1)"
)


@pytest.fixture
def database() -> Iterator[ThrowawayDatabase]:
    """Une base migrée jusqu'à la version d'avant les états."""
    with database_migrated_to(VERSION_BEFORE_STATUS, "t124") as grades:
        yield grades


def test_existing_grades_become_graded_without_changing(database: ThrowawayDatabase) -> None:
    database.rows(ADD_GRADE.format(student=1, grade="14.5", date="2026-10-01"))
    database.rows(ADD_GRADE.format(student=2, grade=0, date="2026-10-01"))

    migrated = database.migrate()

    assert migrated.returncode == 0, migrated.stdout + migrated.stderr
    assert database.rows(STATUSES_AND_GRADES) == [
        ["1", "graded", "14.50"],
        ["2", "graded", "0.00"],
    ]


@pytest.mark.parametrize(
    ("status", "grade", "constraint"),
    [
        ("graded", "NULL", "CK_classical_evaluation_graded"),
        ("exempted", "12", "CK_classical_evaluation_graded"),
        ("excused_absence", "0", "CK_classical_evaluation_graded"),
        ("failed", "NULL", "CK_classical_evaluation_status"),
    ],
)
def test_the_database_refuses_a_status_that_contradicts_the_grade(
    database: ThrowawayDatabase, status: str, grade: str, constraint: str
) -> None:
    assert database.migrate().returncode == 0

    refused = database.sql(ADD_ASSESSMENT.format(student=1, status=status, grade=grade))

    assert constraint in refused.stderr
    assert database.rows(STATUSES_AND_GRADES) == []


def test_an_absence_has_no_grade_and_a_coefficient_is_positive(database: ThrowawayDatabase) -> None:
    assert database.migrate().returncode == 0
    database.rows(ADD_ASSESSMENT.format(student=1, status="excused_absence", grade="NULL"))
    database.rows(ADD_ASSESSMENT.format(student=2, status="unexcused_absence", grade="NULL"))
    database.rows(ADD_ASSESSMENT.format(student=3, status="exempted", grade="NULL"))

    assert [row[1:] for row in database.rows(STATUSES_AND_GRADES)] == [
        ["excused_absence", "vide"],
        ["unexcused_absence", "vide"],
        ["exempted", "vide"],
    ]
    for coefficient in ("0", "-1"):
        of_assessment = database.sql(
            "INSERT INTO `LNM_assessment_coefficient` "
            f"VALUES (1, 1, '2026-10-01 10:00:00', {coefficient})"
        )
        of_module = database.sql(
            f"INSERT INTO `MAQUETTE_module_coefficient` VALUES (1, 1, {coefficient})"
        )
        assert "CK_assessment_coefficient_positive" in of_assessment.stderr
        assert "CK_module_coefficient_positive" in of_module.stderr


def test_the_personal_data_export_says_the_status(database: ThrowawayDatabase) -> None:
    assert database.migrate().returncode == 0
    database.rows(
        "INSERT INTO `LNM_etudiant` (`id_etudiant`, `nom`, `prenom`, `mail`, `id_promo`) "
        "VALUES (1, 'Fictif', 'Alice', 'alice@example.org', 1)"
    )
    database.rows(ADD_ASSESSMENT.format(student=1, status="excused_absence", grade="NULL"))

    exported = personal_data.export_personal_data(
        1, sql_runner=lambda query: database.rows(query.strip().rstrip(";"))[0][0]
    )

    [assessment] = exported["classical_evaluations"]
    assert (assessment["assessment_status"], assessment["evaluation"]) == ("excused_absence", None)
