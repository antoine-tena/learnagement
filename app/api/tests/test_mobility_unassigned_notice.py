"""Qui apprend qu'il n'a pas de place : une fois la saisie close puis l'affectation faite."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from tests.mobility_helpers import (
    RI_USER,
    client_as,
    load_mobility_database,
    run_script,
    student_user,
)

# Avec le jeu fixe, la seule place S8 de l'université 10 revient à l'étudiant 6, mieux classé
# que l'étudiant 1 ; l'étudiant 9 n'a fait aucun vœu.
UNPLACED_STUDENT = 1
PLACED_STUDENT = 6
NO_WISH_STUDENT = 9


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Engine:
    database = load_mobility_database(monkeypatch, tmp_path)
    run_script(database, f"INSERT INTO LNM_etudiant VALUES ({NO_WISH_STUDENT}, 1, 0.0)")
    return database


def _as_international_office(monkeypatch: pytest.MonkeyPatch, path: str, **body: object) -> None:
    client: TestClient = client_as(monkeypatch, RI_USER)
    assert client.post(path, **body).status_code == 200


def _close_wishes(monkeypatch: pytest.MonkeyPatch) -> None:
    _as_international_office(monkeypatch, "/university/admin/wishes/force-submit")


def _run_assignment(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"annee_scolaire": "2026-2027"}
    _as_international_office(monkeypatch, "/university/admin/assignment/run", json=payload)


def _is_told_unassigned(monkeypatch: pytest.MonkeyPatch, id_etudiant: int) -> bool:
    client = client_as(monkeypatch, student_user(id_etudiant))
    status = client.get(f"/university/etudiant/{id_etudiant}/campaign-status")
    assert status.status_code == 200
    is_unassigned: bool = status.json()["is_unassigned"]
    return is_unassigned


@pytest.mark.usefixtures("engine")
@pytest.mark.parametrize(
    ("id_etudiant", "is_expected"),
    [(UNPLACED_STUDENT, True), (PLACED_STUDENT, False), (NO_WISH_STUDENT, False)],
    ids=["sans-place", "affecte", "sans-voeu"],
)
def test_after_the_assignment_only_the_student_without_a_place_is_told(
    monkeypatch: pytest.MonkeyPatch, id_etudiant: int, is_expected: bool
) -> None:
    _close_wishes(monkeypatch)
    _run_assignment(monkeypatch)

    assert _is_told_unassigned(monkeypatch, id_etudiant) is is_expected


@pytest.mark.usefixtures("engine")
def test_nobody_is_told_before_the_assignment(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _is_told_unassigned(monkeypatch, UNPLACED_STUDENT) is False
    _close_wishes(monkeypatch)

    assert _is_told_unassigned(monkeypatch, UNPLACED_STUDENT) is False


@pytest.mark.parametrize(
    "run_left_behind",
    ["started_at = '2025-11-01 00:00:00'", "state = 'failed'"],
    ids=["campagne-precedente", "calcul-en-echec"],
)
def test_a_run_that_published_nothing_tells_nobody(
    monkeypatch: pytest.MonkeyPatch, engine: Engine, run_left_behind: str
) -> None:
    _close_wishes(monkeypatch)
    _run_assignment(monkeypatch)
    run_script(engine, f"UPDATE MOB_assignment_run SET {run_left_behind}")

    assert _is_told_unassigned(monkeypatch, UNPLACED_STUDENT) is False
