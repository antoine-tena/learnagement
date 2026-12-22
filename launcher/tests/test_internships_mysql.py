"""La clé des stages (étudiant, date de début), sur une base MySQL 8.4 jetable."""

from collections.abc import Iterator
from contextlib import AbstractContextManager

import pytest

from launcher.tests.throwaway_mysql import ThrowawayDatabase, database_migrated_to, needs_mysql

pytestmark = needs_mysql
VERSION_BEFORE_INTERNSHIP_KEY = "0.5.5"
TITLE_MAX_LENGTH = 255

ADD_INTERNSHIP = (
    "INSERT INTO `LNM_stage` (`entreprise`, `intitule`, `description`, `ville`, `date_debut`, "
    "`date_fin`, `nature`, `id_etudiant`) VALUES ('Entreprise Fictive', '{title}', 'd', "
    "'Annecy', '{start}', '2027-08-31', 'n', {student})"
)
ALL_INTERNSHIPS = "SELECT `id_etudiant`, `date_debut`, `intitule` FROM `LNM_stage` ORDER BY 1, 2, 3"


def add_internship(student: int, title: str = "Développeur web", start: str = "2027-04-05") -> str:
    return ADD_INTERNSHIP.format(student=student, title=title, start=start)


def before_the_key() -> AbstractContextManager[ThrowawayDatabase]:
    return database_migrated_to(VERSION_BEFORE_INTERNSHIP_KEY, "t111")


@pytest.fixture(scope="module")
def migrated_database() -> Iterator[ThrowawayDatabase]:
    """Une base à jour, partagée par les tests de la clé : un conteneur coûte une minute."""
    with before_the_key() as internships:
        assert internships.migrate().returncode == 0
        yield internships


@pytest.fixture
def database(migrated_database: ThrowawayDatabase) -> ThrowawayDatabase:
    migrated_database.rows("DELETE FROM `LNM_stage`")
    return migrated_database


def test_two_students_hold_the_same_title_at_the_same_company(database: ThrowawayDatabase) -> None:
    database.rows(add_internship(student=1))
    database.rows(add_internship(student=2))
    database.rows(add_internship(student=1, start="2028-04-05"))

    assert database.rows("SELECT COUNT(*) FROM `LNM_stage`") == [["3"]]


def test_a_student_cannot_start_two_internships_the_same_day(database: ThrowawayDatabase) -> None:
    database.rows(add_internship(student=1))

    refused = database.sql(add_internship(student=1, title="Autre intitulé"))

    assert "Duplicate entry" in refused.stderr
    assert database.rows("SELECT COUNT(*) FROM `LNM_stage`") == [["1"]]


def test_a_title_holds_255_characters(database: ThrowawayDatabase) -> None:
    title = "é" * TITLE_MAX_LENGTH

    database.rows(add_internship(student=1, title=title))

    assert database.rows("SELECT CHAR_LENGTH(`intitule`) FROM `LNM_stage`") == [["255"]]
    too_long = add_internship(student=2, title=title + "é")
    assert "Data too long" in database.sql(too_long).stderr


def test_migration_stops_without_erasing_internships_that_break_the_key() -> None:
    with before_the_key() as database:
        database.rows("DELETE FROM `LNM_stage`")
        database.rows(add_internship(student=1, title="Premier"))
        database.rows(add_internship(student=1, title="Second"))
        before = database.rows(ALL_INTERNSHIPS)

        migrated = database.migrate()

        assert migrated.returncode != 0
        complaint = "1 couple(s) (etudiant, date de debut) en double"
        assert complaint in migrated.stdout + migrated.stderr
        assert database.rows(ALL_INTERNSHIPS) == before
        # La reprise de docs/prod.md : corriger, effacer l'échec, relancer.
        database.rows("DELETE FROM `LNM_stage` WHERE `intitule` = 'Second'")
        assert database.flyway("repair").returncode == 0
        assert database.migrate().returncode == 0
