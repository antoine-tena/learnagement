"""L'affectation prend les quotas de l'année scolaire demandée, jamais une année supposée."""

from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from core import clock
from core.clock import CAMPUS_TIME_ZONE
from tests import mobility_helpers

RUN_URL = "/university/admin/assignment/run"
QUOTAS_URL = "/university/admin/mobility-quotas"
SCHOOL_YEAR_URL = "/university/school-year"

# Un stage ne prend aucune place de départ : seuls les séjours en université consomment le quota.
USED_PLACES_QUERY = """
    SELECT a.id_etudiant FROM MOB_assignment a
    JOIN MOB_partner_university u ON u.id_partner_university = a.id_partner_university
    WHERE a.status = 'pending' AND u.type != 'stage'
"""

# Filière 1 : 1 place en 2025-2026, 3 en 2026-2027 ; chaque université a assez de places.
QUOTAS_OF_TWO_YEARS = """
DELETE FROM MOB_filiere_quota;
INSERT INTO MOB_filiere_quota VALUES (1, '2025-2026', 8, 1), (1, '2026-2027', 8, 3);
UPDATE MOB_partner_university SET S8_total_places = 5 WHERE type != 'stage';
UPDATE MOB_partner_university_places SET number_of_places = 5
"""


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Engine:
    engine = mobility_helpers.load_mobility_database(monkeypatch, tmp_path)
    mobility_helpers.run_script(engine, QUOTAS_OF_TWO_YEARS)
    return engine


@pytest.fixture
def ri_client(monkeypatch: pytest.MonkeyPatch, engine: Engine) -> TestClient:
    return mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)


@pytest.mark.parametrize(("school_year", "used_places"), [("2025-2026", 1), ("2026-2027", 3)])
def test_run_uses_the_quotas_of_the_requested_year(
    engine: Engine, ri_client: TestClient, school_year: str, used_places: int
) -> None:
    ri_client.post(RUN_URL, json={"annee_scolaire": school_year})

    assert len(mobility_helpers.read_rows(engine, USED_PLACES_QUERY)) == used_places


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"annee_scolaire": ""},
        {"annee_scolaire": "2026"},
        {"annee_scolaire": "2026/2027"},
        {"annee_scolaire": "2026-2028"},
        {"annee_scolaire": "2027-2026"},
        {"annee_scolaire": None},
    ],
)
def test_run_without_a_well_formed_year_is_refused(
    engine: Engine, ri_client: TestClient, payload: dict[str, str | None]
) -> None:
    response = ri_client.post(RUN_URL, json=payload)

    assert response.status_code == 422
    assert mobility_helpers.read_rows(engine, "SELECT * FROM MOB_assignment_run") == []


@pytest.mark.parametrize("school_year", ["2026", "2026-2028"])
def test_quotas_of_a_malformed_year_are_refused(
    engine: Engine, ri_client: TestClient, school_year: str
) -> None:
    saved = ri_client.post(QUOTAS_URL, json={"annee_scolaire": school_year, "quotas": []})
    read = ri_client.get(QUOTAS_URL, params={"annee_scolaire": school_year})

    assert (saved.status_code, read.status_code) == (422, 422)


def test_the_api_gives_the_current_school_year(
    monkeypatch: pytest.MonkeyPatch, ri_client: TestClient
) -> None:
    autumn = datetime(2026, 10, 15, 12, tzinfo=CAMPUS_TIME_ZONE)
    monkeypatch.setattr(clock, "campus_now", lambda: autumn)

    assert ri_client.get(SCHOOL_YEAR_URL).json() == {"annee_scolaire": "2026-2027"}
