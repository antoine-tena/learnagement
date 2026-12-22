"""La migration des notes décimales, sur une base MySQL 8.4 jetable montée par Flyway."""

from collections.abc import Iterator

import pytest

from launcher.tests.throwaway_mysql import ThrowawayDatabase, database_migrated_to, needs_mysql

pytestmark = needs_mysql
VERSION_BEFORE_DECIMAL_GRADES = "0.5.4"

ADD_GRADE = (
    "INSERT INTO `ETU_classical_evaluation` "
    "(`id_etudiant`, `id_evaluation_type`, `evaluation`, `date`, `id_module`) "
    "VALUES ({student}, 1, {grade}, '{date} 10:00:00', 1)"
)
ALL_GRADES = "SELECT `id_etudiant`, `evaluation` FROM `ETU_classical_evaluation` ORDER BY 1, `date`"


@pytest.fixture
def database() -> Iterator[ThrowawayDatabase]:
    """Une base migrée jusqu'à la version d'avant les notes décimales."""
    with database_migrated_to(VERSION_BEFORE_DECIMAL_GRADES, "t109") as grades:
        yield grades


def test_grades_become_decimal_without_changing(database: ThrowawayDatabase) -> None:
    database.rows(ADD_GRADE.format(student=1, grade=14, date="2026-10-01"))
    database.rows(ADD_GRADE.format(student=2, grade=0, date="2026-10-01"))

    migrated = database.migrate()

    assert migrated.returncode == 0, migrated.stdout + migrated.stderr
    assert database.rows(ALL_GRADES) == [["1", "14.00"], ["2", "0.00"]]
    database.rows(ADD_GRADE.format(student=3, grade="12.5", date="2026-10-01"))
    database.rows(ADD_GRADE.format(student=3, grade="13", date="2026-11-01"))
    of_student = "FROM `ETU_classical_evaluation` WHERE `id_etudiant` = 3"
    assert database.rows(f"SELECT `evaluation` {of_student} ORDER BY `date` LIMIT 1") == [["12.50"]]
    assert database.rows(f"SELECT AVG(`evaluation`) {of_student}") == [["12.750000"]]


def test_a_grade_is_corrected_in_place_and_stays_within_bounds(database: ThrowawayDatabase) -> None:
    assert database.migrate().returncode == 0
    first = ADD_GRADE.format(student=1, grade=12, date="2026-10-01")
    database.rows(first)

    again = database.sql(ADD_GRADE.format(student=1, grade=15, date="2026-10-01"))
    correction = ADD_GRADE.format(student=1, grade="15.25", date="2026-10-01")
    database.rows(f"{correction} ON DUPLICATE KEY UPDATE `evaluation` = 15.25")

    assert "Duplicate entry" in again.stderr
    assert database.rows(ALL_GRADES) == [["1", "15.25"]]
    for grade in ("20.01", "-0.5"):
        refused = database.sql(ADD_GRADE.format(student=2, grade=grade, date="2026-10-01"))
        assert "CK_classical_evaluation_range" in refused.stderr


@pytest.mark.parametrize(
    ("grades", "complaint"),
    [((12, 15), "0 hors de 0-20, 1 en double"), ((21,), "1 hors de 0-20, 0 en double")],
)
def test_migration_stops_without_touching_grades_it_cannot_keep(
    database: ThrowawayDatabase, grades: tuple[int, ...], complaint: str
) -> None:
    for grade in grades:
        database.rows(ADD_GRADE.format(student=1, grade=grade, date="2026-10-01"))

    migrated = database.migrate()

    assert migrated.returncode != 0
    assert complaint in migrated.stdout + migrated.stderr
    assert database.rows(ALL_GRADES) == [["1", str(grade)] for grade in grades]
    # La reprise de docs/prod.md : corriger, effacer l'échec, relancer.
    database.rows("DELETE FROM `ETU_classical_evaluation` WHERE `evaluation` <> 12")
    assert database.flyway("repair").returncode == 0
    assert database.migrate().returncode == 0
