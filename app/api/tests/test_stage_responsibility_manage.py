"""Tests de suppression et modification de stage selon la responsabilité « stage »."""

import sqlite3

import pytest

from models.user import User
from tests.stage_responsibility_helpers import (
    FORBIDDEN,
    MATRIX,
    OK,
    PROFILES,
    STUDENTS,
    CallAs,
    call_as,
    db,
    make_teacher,
    post_stage,
    stage,
    stages_of,
)

__all__ = ["call_as", "db"]


def insert_stage(db: sqlite3.Connection, id_etudiant: int) -> int:
    cursor = db.execute(
        "INSERT INTO LNM_stage (entreprise, `intitulé`, description, ville, date_debut, date_fin,"
        " nature, id_etudiant) VALUES ('ACME', ?, 'd', 'Annecy', '2027-04-01', '2027-08-31',"
        " 'ingénieur', ?)",
        (f"Stage {id_etudiant}", id_etudiant),
    )
    db.commit()
    return int(cursor.lastrowid or 0)


def teacher_of(db: sqlite3.Connection, id_stage: int) -> int | None:
    row = db.execute("SELECT id_enseignant FROM LNM_stage WHERE id_stage = ?", (id_stage,))
    return row.fetchone()[0]  # type: ignore[no-any-return]


@pytest.mark.parametrize(("profile", "id_etudiant", "allowed"), MATRIX)
def test_delete_stage_according_to_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int, allowed: bool
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    id_stage = insert_stage(db, id_etudiant)

    r = call_as(teacher, "DELETE", f"/etudiants/{id_etudiant}/stages/{id_stage}")

    assert r.status_code == (OK if allowed else FORBIDDEN)
    assert stages_of(db, id_etudiant) == (0 if allowed else 1)


@pytest.mark.parametrize(("profile", "id_etudiant", "allowed"), MATRIX)
def test_patch_stage_teacher_according_to_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int, allowed: bool
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    id_stage = insert_stage(db, id_etudiant)

    r = call_as(
        teacher,
        "PATCH",
        f"/etudiants/{id_etudiant}/stages/{id_stage}",
        json={"id_enseignant": 9},
    )

    assert r.status_code == (OK if allowed else FORBIDDEN)
    assert teacher_of(db, id_stage) == (9 if allowed else None)


def test_the_student_in_the_url_does_not_widen_the_scope(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    """Un responsable IDU ne retire pas le stage d'un étudiant SEA en écrivant un étudiant IDU."""
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])
    id_stage = insert_stage(db, 201)  # SEA3

    r = call_as(teacher, "DELETE", f"/etudiants/101/stages/{id_stage}")

    assert r.status_code == FORBIDDEN
    assert stages_of(db, 201) == 1


def test_unknown_stage_is_refused_to_a_teacher_but_not_to_the_study_manager(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "global", [stage()])
    manager = User(
        id=70,
        prenom="re",
        nom="re",
        ExplicitSecondaryK="re",
        main_role="administratif",
        roles=["connected_user", "administratif", "responsable_etudes"],
    )

    assert call_as(teacher, "DELETE", "/etudiants/101/stages/999").status_code == FORBIDDEN
    assert call_as(manager, "DELETE", "/etudiants/101/stages/999").status_code == OK


def test_study_manager_creates_for_any_student(call_as: CallAs, db: sqlite3.Connection) -> None:
    manager = User(
        id=70,
        prenom="re",
        nom="re",
        ExplicitSecondaryK="re",
        main_role="administratif",
        roles=["connected_user", "administratif", "responsable_etudes"],
    )
    for id_etu in STUDENTS:
        assert post_stage(call_as, manager, id_etu, id_enseignant="9").status_code == OK
    assert teacher_of(db, 1) == 9
