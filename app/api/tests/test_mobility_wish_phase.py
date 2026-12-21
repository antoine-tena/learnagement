"""Après la clôture de la phase de saisie, aucun étudiant ne modifie plus ses vœux."""

from pathlib import Path

import pytest
from sqlalchemy import Engine

from tests import mobility_helpers

WITH_WISHES_ID = 6  # un vœu (université 10, S8) non soumis
WITHOUT_WISHES_ID = 9  # aucun vœu à la clôture
CLOSED_DETAIL = (
    "La saisie des vœux est close : ils ne peuvent plus être ajoutés, modifiés ni soumis."
)
WISHES_SQL = (
    "SELECT id_etudiant, id_partner_university, id_semestre, priority, submission_date "
    "FROM MOB_wish ORDER BY id_etudiant, priority"
)


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Engine:
    database = mobility_helpers.use_sqlite(monkeypatch, f"sqlite:///{tmp_path}/mobility.db")
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_SCHEMA)
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_DATASET)
    mobility_helpers.run_script(database, "INSERT INTO LNM_etudiant VALUES (9, 1, 0.5)")
    return database


def _close_wishes(monkeypatch: pytest.MonkeyPatch) -> None:
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)
    assert client.post("/university/admin/wishes/force-submit").status_code == 200


@pytest.mark.parametrize("id_etudiant", [WITH_WISHES_ID, WITHOUT_WISHES_ID])
@pytest.mark.parametrize(
    ("method", "suffix"),
    [
        ("POST", "wish/20"),
        ("POST", "wish/10/semestre/8/move/down"),
        ("DELETE", "wish/10/semestre/8"),
        ("POST", "wishes/submit"),
    ],
    ids=["add", "move", "delete", "submit"],
)
def test_closed_phase_refuses_student_writes(
    monkeypatch: pytest.MonkeyPatch,
    engine: Engine,
    id_etudiant: int,
    method: str,
    suffix: str,
) -> None:
    _close_wishes(monkeypatch)
    wishes_at_closing = mobility_helpers.read_rows(engine, WISHES_SQL)
    student = mobility_helpers.student_user(id_etudiant)
    client = mobility_helpers.client_as(monkeypatch, student)

    response = client.request(method, f"/university/etudiant/{id_etudiant}/{suffix}")

    assert (response.status_code, response.json()) == (409, {"detail": CLOSED_DETAIL})
    assert mobility_helpers.read_rows(engine, WISHES_SQL) == wishes_at_closing
