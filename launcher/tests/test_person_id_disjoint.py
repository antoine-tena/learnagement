"""Tests de disjointure des numéros de personnes et de renumérotation (learnagement#T-71)."""

import random
import sqlite3
from pathlib import Path

import pytest

from launcher.fake_data import FakeDataSize
from launcher.fake_data.generator import build_people

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations"


@pytest.mark.parametrize("size", list(FakeDataSize))
def test_fake_people_ids_are_disjoint_across_all_three_tables(size: FakeDataSize) -> None:
    students, teachers, staff = build_people(random.Random(1), size)
    student_ids = {person.id for person in students}
    teacher_ids = {person.id for person in teachers}
    staff_ids = {person.id for person in staff}

    assert student_ids.isdisjoint(teacher_ids)
    assert student_ids.isdisjoint(staff_ids)
    assert teacher_ids.isdisjoint(staff_ids)

    all_ids = student_ids | teacher_ids | staff_ids
    expected_count = len(students) + len(teachers) + len(staff)
    assert len(all_ids) == expected_count
    assert all_ids == set(range(1, expected_count + 1))


def test_renumbering_preserves_absences_internships_roles_and_responsibilities() -> None:
    """Cas 4 : après renumérotation, absences, stages, rôles et responsabilités suivent."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE LNM_enseignant (id_enseignant INTEGER PRIMARY KEY, mail TEXT UNIQUE);
        CREATE TABLE LNM_administratif (id_administratif INTEGER PRIMARY KEY, mail TEXT UNIQUE);
        CREATE TABLE LNM_etudiant (id_etudiant INTEGER PRIMARY KEY, mail TEXT UNIQUE);
        CREATE TABLE CLASS_absence (id_session INTEGER, id_etudiant INTEGER);
        CREATE TABLE LNM_stage (
            id_stage INTEGER PRIMARY KEY, id_etudiant INTEGER, id_enseignant INTEGER
        );
        CREATE TABLE LNM_enseignant_as_role (id_enseignant INTEGER, id_role INTEGER);
        CREATE TABLE LNM_administratif_as_role (id_administratif INTEGER, id_role INTEGER);
        CREATE TABLE LNM_enseignant_responsabilites (
            id_enseignant INTEGER, id_responsabilite INTEGER
        );
        CREATE VIEW account_id AS
            SELECT id_etudiant AS id, 'LNM_etudiant' AS source_table
            FROM LNM_etudiant
            UNION ALL
            SELECT id_enseignant AS id, 'LNM_enseignant' AS source_table
            FROM LNM_enseignant
            UNION ALL
            SELECT id_administratif AS id, 'LNM_administratif' AS source_table
            FROM LNM_administratif;

        INSERT INTO LNM_enseignant VALUES (1, 'prof@example.org'), (2, 'prof2@example.org');
        INSERT INTO LNM_administratif VALUES (1, 'admin@example.org');
        INSERT INTO LNM_etudiant VALUES (1, 'etu1@example.org'), (2, 'etu2@example.org');
        INSERT INTO CLASS_absence VALUES (100, 1), (101, 2);
        INSERT INTO LNM_stage VALUES (50, 1, 2);
        INSERT INTO LNM_enseignant_as_role VALUES (1, 10);
        INSERT INTO LNM_administratif_as_role VALUES (1, 20);
        INSERT INTO LNM_enseignant_responsabilites VALUES (1, 30);
        """
    )

    def snapshot() -> dict[str, list[tuple[object, ...]]]:
        return {
            "absences": conn.execute(
                "SELECT a.id_session, e.mail FROM CLASS_absence a "
                "JOIN LNM_etudiant e ON e.id_etudiant = a.id_etudiant ORDER BY a.id_session"
            ).fetchall(),
            "stages": conn.execute(
                "SELECT s.id_stage, e.mail, t.mail FROM LNM_stage s "
                "JOIN LNM_etudiant e ON e.id_etudiant = s.id_etudiant "
                "JOIN LNM_enseignant t ON t.id_enseignant = s.id_enseignant"
            ).fetchall(),
            "teacher_roles": conn.execute(
                "SELECT t.mail, r.id_role FROM LNM_enseignant_as_role r "
                "JOIN LNM_enseignant t ON t.id_enseignant = r.id_enseignant"
            ).fetchall(),
            "staff_roles": conn.execute(
                "SELECT a.mail, r.id_role FROM LNM_administratif_as_role r "
                "JOIN LNM_administratif a ON a.id_administratif = r.id_administratif"
            ).fetchall(),
            "responsibilities": conn.execute(
                "SELECT t.mail, r.id_responsabilite FROM LNM_enseignant_responsabilites r "
                "JOIN LNM_enseignant t ON t.id_enseignant = r.id_enseignant"
            ).fetchall(),
        }

    before = snapshot()

    # Applique le même algorithme que V0.5.1__renumber_person_ids.sql
    admin_offset = conn.execute("SELECT MAX(id) FROM account_id").fetchone()[0]
    conn.execute(
        "UPDATE LNM_administratif_as_role SET id_administratif = id_administratif + ?",
        (admin_offset,),
    )
    conn.execute(
        "UPDATE LNM_administratif SET id_administratif = id_administratif + ?", (admin_offset,)
    )

    student_offset = conn.execute("SELECT MAX(id) FROM account_id").fetchone()[0]
    conn.execute("UPDATE CLASS_absence SET id_etudiant = id_etudiant + ?", (student_offset,))
    conn.execute("UPDATE LNM_stage SET id_etudiant = id_etudiant + ?", (student_offset,))
    conn.execute("UPDATE LNM_etudiant SET id_etudiant = id_etudiant + ?", (student_offset,))

    assert snapshot() == before
    duplicates = conn.execute(
        "SELECT id FROM account_id GROUP BY id HAVING COUNT(*) > 1"
    ).fetchall()
    assert duplicates == []
    assert conn.execute("SELECT COUNT(*) FROM account_id").fetchone()[0] == 5


def test_data_and_schema_migrations_are_separate_and_guard_unknown_refs() -> None:
    data_sql = (MIGRATIONS_DIR / "V0.5.1__renumber_person_ids.sql").read_text(encoding="utf-8")
    schema_sql = (MIGRATIONS_DIR / "V0.5.2__person_id_no_auto_increment_and_view.sql").read_text(
        encoding="utf-8"
    )

    assert "ALTER TABLE" not in data_sql
    assert "Unknown person ID references" in data_sql
    assert "SIGNAL SQLSTATE '45000'" in data_sql
    assert "MOB_wish.id_etudiant" in data_sql
    assert "CREATE OR REPLACE VIEW `account_id`" in schema_sql
    assert "AUTO_INCREMENT" not in schema_sql.split("ALTER TABLE", maxsplit=1)[1]
