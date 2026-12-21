"""Résultat de l'affectation sur un jeu fixe : de la lecture des vœux à MOB_assignment."""

from pathlib import Path

import pytest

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
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)

    # TestClient joue la tâche de fond avant de rendre la réponse.
    client.post("/university/admin/assignment/run", json={"annee_scolaire": "2026-2027"})

    saved = mobility_helpers.read_rows(
        engine,
        "SELECT id_etudiant, id_partner_university, id_semestre, status "
        "FROM MOB_assignment ORDER BY id_etudiant",
    )
    assert saved == EXPECTED_ASSIGNMENTS
