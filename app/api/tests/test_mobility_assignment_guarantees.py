"""Sur mille campagnes à graine fixe, l'affectation de mobilité tient ses garanties.

Les fautes introduites exprès, plus bas, montrent que le contrôle en attraperait une."""

import copy
import random
from collections.abc import Callable

import pytest

from domains.lnm_mobility_assignment.queries import sort_students_by_z_score
from domains.lnm_mobility_assignment.schemas import MobilityQuota
from tests.mobility_campaigns import Assignments, Campaign, assign, draw_campaign
from tests.mobility_guarantees import Guarantee, broken_guarantees

CAMPAIGN_COUNT = 1000
CAMPAIGN_SEED = 175


@pytest.fixture(scope="module")
def campaigns() -> list[Campaign]:
    rng = random.Random(CAMPAIGN_SEED)
    return [draw_campaign(rng) for _ in range(CAMPAIGN_COUNT)]


def test_every_campaign_keeps_the_guarantees(campaigns: list[Campaign]) -> None:
    broken = {
        number: found
        for number, campaign in enumerate(campaigns)
        if (found := broken_guarantees(campaign, assign(campaign)["assignments"]))
    }

    assert broken == {}


def test_the_same_campaign_gives_the_same_result(campaigns: list[Campaign]) -> None:
    for campaign in campaigns:
        untouched = copy.deepcopy(campaign)

        assert assign(campaign) == assign(copy.deepcopy(campaign))
        assert campaign == untouched


def test_the_campaigns_are_not_trivial(campaigns: list[Campaign]) -> None:
    """Sans refus, sans affectés ni stages, les garanties ne diraient rien."""
    outcomes = [(campaign, assign(campaign)["assignments"]) for campaign in campaigns]
    eligible = sum(len(campaign.students) for campaign, _ in outcomes)
    assigned = sum(len(assignments) for _, assignments in outcomes)
    on_stage = sum(
        a["id_partner_university"] in campaign.places["stages"]
        for campaign, assignments in outcomes
        for a in assignments
    )

    assert eligible > 5000
    assert 0.2 < assigned / eligible < 0.8
    assert on_stage > 100


def test_the_earlier_submission_wins_a_tie() -> None:
    late = {"id_etudiant": 1, "z_score": 1.5, "submission_date": "2026-11-02"}
    early = {"id_etudiant": 2, "z_score": 1.5, "submission_date": "2026-11-01"}

    assert sort_students_by_z_score([late, early]) == [early, late]
    assert sort_students_by_z_score([early, late]) == [early, late]


def _shifted_quotas(campaign: Campaign, shift: int) -> Campaign:
    faulty = copy.deepcopy(campaign)
    faulty.quotas = [
        MobilityQuota(
            id_filiere=q.id_filiere, id_semestre=q.id_semestre, places=max(q.places + shift, 0)
        )
        for q in campaign.quotas
    ]
    return faulty


def _without_specialty_limit(campaign: Campaign) -> Assignments:
    faulty = copy.deepcopy(campaign)
    for university in faulty.places["global_places"]:
        faulty.places["specialty_places"][university] = {
            f"{program}_{year}": 99 for program in (1, 2, 3) for year in (4, 5)
        }
    return list(assign(faulty)["assignments"])


def _serving_twice(campaign: Campaign) -> Assignments:
    assignments = list(assign(campaign)["assignments"])
    return assignments + assignments[:1]


INJECTED_FAULTS: dict[str, tuple[Callable[[Campaign], Assignments], Guarantee]] = {
    "un-quota-de-trop": (
        lambda c: assign(_shifted_quotas(c, 1))["assignments"],
        Guarantee.CAPACITY,
    ),
    "un-quota-de-moins": (
        lambda c: assign(_shifted_quotas(c, -1))["assignments"],
        Guarantee.NO_FREE_WISH_REFUSED,
    ),
    "filiere-sans-limite": (_without_specialty_limit, Guarantee.CAPACITY),
    "etudiant-servi-deux-fois": (_serving_twice, Guarantee.ONE_WISH),
}


@pytest.mark.parametrize("fault", INJECTED_FAULTS)
def test_an_injected_fault_is_caught(campaigns: list[Campaign], fault: str) -> None:
    faulty_assign, expected = INJECTED_FAULTS[fault]

    assert any(expected in broken_guarantees(c, faulty_assign(c)) for c in campaigns)
