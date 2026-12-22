"""La migration des notes décimales, sur une base MySQL 8.4 jetable montée par Flyway."""

import os
import shutil
import subprocess
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations"
MYSQL_IMAGE = "docker.io/library/mysql:8.4"
FLYWAY_IMAGE = "docker.io/flyway/flyway:11-alpine"
ROOT_PASSWORD = "testrootpw"
DATABASE_NAME = "learnagement"
VERSION_BEFORE_DECIMAL_GRADES = "0.5.4"
STARTUP_ATTEMPTS = 90

ADD_GRADE = (
    "INSERT INTO `ETU_classical_evaluation` "
    "(`id_etudiant`, `id_evaluation_type`, `evaluation`, `date`, `id_module`) "
    "VALUES ({student}, 1, {grade}, '{date} 10:00:00', 1)"
)
ALL_GRADES = "SELECT `id_etudiant`, `evaluation` FROM `ETU_classical_evaluation` ORDER BY 1, `date`"


def _container_engine() -> str | None:
    for tool in ("podman", "docker"):
        found = shutil.which(tool)
        if found and all(
            subprocess.run([found, "image", "inspect", image], capture_output=True).returncode == 0
            for image in (MYSQL_IMAGE, FLYWAY_IMAGE)
        ):
            return found
    return None


ENGINE = _container_engine()
pytestmark = pytest.mark.skipif(
    ENGINE is None, reason="podman/docker avec images mysql:8.4 et flyway:11-alpine requis"
)


@dataclass(frozen=True)
class GradesDatabase:
    container: str

    def run(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
        assert ENGINE is not None
        return subprocess.run([ENGINE, *args], input=stdin, capture_output=True, text=True)

    def sql(self, query: str) -> subprocess.CompletedProcess[str]:
        """Joue `query` sans contrôle des clés étrangères : les notes suffisent au test."""
        client = ["mysql", "-h127.0.0.1", "-uroot", f"-p{ROOT_PASSWORD}", "-N", "-B"]
        script = f"SET FOREIGN_KEY_CHECKS = 0;\n{query};\n"
        return self.run("exec", "-i", self.container, *client, DATABASE_NAME, stdin=script)

    def rows(self, query: str) -> list[list[str]]:
        answer = self.sql(query)
        assert answer.returncode == 0, answer.stderr
        return [line.split("\t") for line in answer.stdout.splitlines()]

    def flyway(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        url = f"jdbc:mysql://127.0.0.1:3306/{DATABASE_NAME}?allowPublicKeyRetrieval=true"
        return self.run(
            *["run", "--rm", "--network", f"container:{self.container}"],
            *["-v", f"{MIGRATIONS_DIR}:/flyway/sql:ro,Z", FLYWAY_IMAGE],
            *[f"-url={url}&useSSL=false", "-user=root", f"-password={ROOT_PASSWORD}"],
            *arguments,
        )

    def migrate(self, *options: str) -> subprocess.CompletedProcess[str]:
        return self.flyway(*options, "migrate")


@pytest.fixture
def database() -> Iterator[GradesDatabase]:
    """Une base migrée jusqu'à la version d'avant les notes décimales."""
    grades = GradesDatabase(f"learnagement-t109-{os.getpid()}-{time.monotonic_ns()}")
    environment = [f"MYSQL_ROOT_PASSWORD={ROOT_PASSWORD}", f"MYSQL_DATABASE={DATABASE_NAME}"]
    options = [option for value in environment for option in ("-e", value)]
    grades.run("run", "-d", "--rm", "--name", grades.container, *options, MYSQL_IMAGE)
    try:
        for _ in range(STARTUP_ATTEMPTS):
            if grades.sql("SELECT 1").returncode == 0:
                break
            time.sleep(1)
        migrated = grades.migrate(f"-target={VERSION_BEFORE_DECIMAL_GRADES}")
        assert migrated.returncode == 0, migrated.stdout + migrated.stderr
        yield grades
    finally:
        grades.run("rm", "-f", "-v", grades.container)


def test_grades_become_decimal_without_changing(database: GradesDatabase) -> None:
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


def test_a_grade_is_corrected_in_place_and_stays_within_bounds(database: GradesDatabase) -> None:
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
    database: GradesDatabase, grades: tuple[int, ...], complaint: str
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
