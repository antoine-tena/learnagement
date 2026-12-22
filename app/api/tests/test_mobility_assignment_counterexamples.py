"""Les deux garanties fausses aujourd'hui, chacune sur son plus petit cas.

Corriger l'algorithme reste à décider : un test qui passe ici fait échouer la suite, pour qu'on
retire sa marque."""

from pathlib import Path

import pytest

from domains.lnm_mobility_assignment.schemas import MobilityQuota
from tests.mobility_campaigns import Campaign, assign
from tests.mobility_helpers import (
    RI_USER,
    client_as,
    load_mobility_database,
    read_rows,
    run_script,
)

# Une seule place, deux candidats ; l'étudiant 2, moins bien classé, l'a déjà acceptée.
_ACCEPTED_PLACE = """
DELETE FROM LNM_etudiant;
DELETE FROM MOB_partner_university;
DELETE FROM MOB_partner_university_places;
DELETE FROM MOB_filiere_quota;
DELETE FROM MOB_wish;
DELETE FROM MOB_assignment;
INSERT INTO LNM_etudiant VALUES (1, 1, 2.0), (2, 1, 1.0);
INSERT INTO MOB_partner_university VALUES (10, 'ERASMUS', 1, 0);
INSERT INTO MOB_partner_university_places VALUES (10, 1, 4, 1);
INSERT INTO MOB_filiere_quota VALUES (1, '2026-2027', 8, 5);
INSERT INTO MOB_wish
    (id_etudiant, id_partner_university, id_semestre, priority, submission_date) VALUES
    (1, 10, 8, 1, '2026-11-01'), (2, 10, 8, 1, '2026-11-01');
INSERT INTO MOB_assignment (id_etudiant, id_partner_university, id_semestre, status) VALUES
    (2, 10, 8, 'accepted')
"""


@pytest.mark.xfail(
    strict=True, reason="à note et date égales, l'ordre des lignes lues en base décide"
)
def test_the_same_students_in_another_order_get_the_same_result() -> None:
    # La clôture donne la même date d'envoi à tous les retardataires.
    students = [
        {"id_etudiant": n, "id_filiere": 1, "z_score": 0.0, "submission_date": "2026-11-01"}
        for n in (1, 2)
    ]
    wishes = [{"id_etudiant": n, "id_partner_university": 10, "id_semestre": 8} for n in (1, 2)]
    places = {
        "global_places": {"10": {"S8": 1, "S9": 0}},
        "specialty_places": {"10": {"1_4": 1}},
        "stages": [],
    }
    quotas = [MobilityQuota(id_filiere=1, id_semestre=8, places=1)]
    campaign = Campaign(students, wishes, places, quotas)
    reversed_campaign = Campaign(students[::-1], wishes, places, quotas)

    assert assign(campaign)["assignments"] == assign(reversed_campaign)["assignments"]


@pytest.mark.xfail(strict=True, reason="une relance ne compte pas les places déjà acceptées")
def test_a_run_counts_the_places_already_accepted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    engine = load_mobility_database(monkeypatch, tmp_path)
    run_script(engine, _ACCEPTED_PLACE)
    launched = client_as(monkeypatch, RI_USER).post(
        "/university/admin/assignment/run", json={"annee_scolaire": "2026-2027"}
    )
    assert launched.status_code == 200

    holders = read_rows(engine, "SELECT id_etudiant FROM MOB_assignment ORDER BY id_etudiant")

    assert len(holders) <= 1
