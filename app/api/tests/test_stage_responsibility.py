"""Création d'un stage (POST /etudiants/{id_etudiant}/stage) selon la responsabilité « stage »."""

import sqlite3

import pytest
from httpx import Response

from models.user import User
from tests.stage_responsibility_helpers import (
    FORBIDDEN,
    MATRIX,
    NO_STAGE_PROFILES,
    NOT_FOUND,
    OK,
    PROFILES,
    STUDENTS,
    CallAs,
    call_as,
    db,
    is_covered,
    make_teacher,
    post_stage,
    stage,
    stages_of,
)

__all__ = ["call_as", "db"]


@pytest.mark.parametrize(("profile", "id_etudiant", "allowed"), MATRIX)
def test_create_stage_according_to_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int, allowed: bool
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])

    r = post_stage(call_as, teacher, id_etudiant)

    if allowed:
        assert r.status_code == OK, f"{profile} devrait pouvoir créer un stage: {r.text}"
        assert stages_of(db, id_etudiant) == 1
    else:
        assert r.status_code == FORBIDDEN, f"{profile} ne devrait pas pouvoir créer de stage"
        assert stages_of(db, id_etudiant) == 0


def test_global_stage_resp_can_create_for_any_student(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "global", [stage()])
    for id_etu in STUDENTS:
        assert post_stage(call_as, teacher, id_etu).status_code == OK
    assert db.execute("SELECT COUNT(*) FROM LNM_stage").fetchone()[0] == len(STUDENTS)


def test_idu_stage_resp_can_create_only_for_idu_students(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])
    assert post_stage(call_as, teacher, 101).status_code == OK
    assert post_stage(call_as, teacher, 102).status_code == OK
    assert post_stage(call_as, teacher, 201).status_code == FORBIDDEN
    assert post_stage(call_as, teacher, 202).status_code == FORBIDDEN


def test_idu_3_stage_resp_can_create_only_for_idu_3_students(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    teacher = make_teacher(50, "idu3", [stage(filiere="IDU", annee="3")])
    assert post_stage(call_as, teacher, 101).status_code == OK
    assert post_stage(call_as, teacher, 102).status_code == FORBIDDEN
    assert post_stage(call_as, teacher, 201).status_code == FORBIDDEN
    assert post_stage(call_as, teacher, 202).status_code == FORBIDDEN


@pytest.mark.parametrize("profile", NO_STAGE_PROFILES)
@pytest.mark.parametrize("id_etudiant", STUDENTS)
def test_teacher_without_stage_responsibility_is_denied(
    call_as: CallAs, db: sqlite3.Connection, profile: str, id_etudiant: int
) -> None:
    teacher = make_teacher(50, profile, NO_STAGE_PROFILES[profile])

    assert post_stage(call_as, teacher, id_etudiant).status_code == FORBIDDEN
    assert stages_of(db, id_etudiant) == 0


def test_scope_uses_real_student_promo_not_request_body(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    """Un responsable IDU ne doit pas contourner le contrôle en déclarant filiere=IDU."""
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])

    r = post_stage(call_as, teacher, 201, filiere="IDU", annee="3", nom_filiere="IDU")

    assert r.status_code == FORBIDDEN
    assert stages_of(db, 201) == 0


def test_unknown_student_is_not_created(call_as: CallAs, db: sqlite3.Connection) -> None:
    teacher = make_teacher(50, "idu", [stage(filiere="IDU")])

    r = post_stage(call_as, teacher, 999)

    assert r.status_code in (FORBIDDEN, NOT_FOUND)
    assert stages_of(db, 999) == 0


def test_student_cannot_create_stage(call_as: CallAs, db: sqlite3.Connection) -> None:
    student = User(
        id=101,
        prenom="e",
        nom="e",
        ExplicitSecondaryK="e",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        responsibilities=[stage()],
    )

    assert post_stage(call_as, student, 101).status_code == FORBIDDEN
    assert stages_of(db, 101) == 0


def assignable_ids(call_as: CallAs, user: User) -> tuple[Response, list[int] | None]:
    r = call_as(user, "GET", "/etudiants/stage_assignable")
    ids = sorted(e["id_etudiant"] for e in r.json()) if r.status_code == OK else None
    return r, ids


@pytest.mark.parametrize("profile", list(PROFILES))
def test_assignable_list_matches_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    expected = sorted(i for i in STUDENTS if is_covered(PROFILES[profile], i))

    r, ids = assignable_ids(call_as, teacher)

    assert r.status_code == OK, r.text
    assert ids == expected


def test_idu_4_stage_resp_sees_only_idu_4_students(call_as: CallAs, db: sqlite3.Connection) -> None:
    teacher = make_teacher(50, "resp_IDU_4", [stage(filiere="IDU", annee="4")])
    _, ids = assignable_ids(call_as, teacher)
    assert ids == [102]


@pytest.mark.parametrize("profile", list(PROFILES))
def test_every_listed_student_can_really_be_assigned(
    call_as: CallAs, db: sqlite3.Connection, profile: str
) -> None:
    teacher = make_teacher(50, profile, PROFILES[profile])
    _, ids = assignable_ids(call_as, teacher)
    for id_etu in ids or []:
        assert post_stage(call_as, teacher, id_etu).status_code == OK


@pytest.mark.parametrize("profile", list(NO_STAGE_PROFILES))
def test_assignable_list_denied_without_stage_responsibility(
    call_as: CallAs, db: sqlite3.Connection, profile: str
) -> None:
    teacher = make_teacher(60, profile, NO_STAGE_PROFILES[profile])
    r = call_as(teacher, "GET", "/etudiants/stage_assignable")
    assert r.status_code == FORBIDDEN


def test_assignable_list_all_students_for_responsable_etudes(
    call_as: CallAs, db: sqlite3.Connection
) -> None:
    resp = User(
        id=70,
        prenom="re",
        nom="re",
        ExplicitSecondaryK="re",
        main_role="enseignant",
        roles=["connected_user", "enseignant", "responsable_etudes"],
        responsibilities=[],
    )
    _, ids = assignable_ids(call_as, resp)
    assert ids == sorted(STUDENTS)


def test_assignable_list_empty_for_student(call_as: CallAs, db: sqlite3.Connection) -> None:
    student = User(
        id=101,
        prenom="e",
        nom="e",
        ExplicitSecondaryK="e",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        responsibilities=[stage()],
    )
    r, ids = assignable_ids(call_as, student)
    assert r.status_code == OK and ids == []
