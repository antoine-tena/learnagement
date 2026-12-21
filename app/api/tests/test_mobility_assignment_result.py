"""Résultat de l'affectation sur un jeu fixe : de la lecture des vœux à MOB_assignment."""

from pathlib import Path

import pytest

import domains.lnm_mobility_assignment as assignment_package
from domains.lnm_mobility_assignment.schemas import AssignmentRunPayload
from tests import mobility_helpers

EXPECTED_ASSIGNMENTS = [
    (1, 10, 8, "pending"),
    (2, 30, 9, "pending"),
    (3, 20, 8, "pending"),
    (4, 20, 8, "pending"),
    (8, 10, 8, "accepted"),
]


def test_assignment_result_on_fixed_dataset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    engine = mobility_helpers.use_sqlite(monkeypatch, f"sqlite:///{tmp_path}/mobility.db")
    mobility_helpers.run_script(engine, mobility_helpers.MOBILITY_SCHEMA)
    mobility_helpers.run_script(engine, mobility_helpers.MOBILITY_DATASET)
    payload = AssignmentRunPayload(annee_scolaire="2026-2027")

    assignment_package.execute_assignment_task(payload, mobility_helpers.RI_USER)

    saved = mobility_helpers.read_rows(
        engine,
        "SELECT id_etudiant, id_partner_university, id_semestre, status "
        "FROM MOB_assignment ORDER BY id_etudiant",
    )
    assert saved == EXPECTED_ASSIGNMENTS
