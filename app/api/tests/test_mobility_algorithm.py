"""Tests unitaires de l'algorithme Round-Robin d'affectation mobilité."""

from domains.lnm_mobility_assignment.algorithm import run_round_robin_assignment
from domains.lnm_mobility_assignment.schemas import MobilityQuota


def _sample_places() -> dict[str, object]:
    return {
        "global_places": {"10": {"S8": 1, "S9": 2}, "20": {"S8": 1, "S9": 1}},
        "specialty_places": {"10": {"1_4": 1, "1_5": 1}, "20": {"1_4": 1, "2_5": 1}},
        "stages": [99],
    }


def test_assigns_s8_and_s9_and_decrements_without_mutating_input() -> None:
    places = _sample_places()
    students = [
        {"id_etudiant": 1, "id_filiere": 1},
        {"id_etudiant": 2, "id_filiere": 1},
    ]
    wishes = [
        {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8},
        {"id_etudiant": 2, "id_partner_university": 10, "id_semestre": 9},
    ]
    quotas = [
        MobilityQuota(id_filiere=1, id_semestre=8, places=2),
        MobilityQuota(id_filiere=1, id_semestre=9, places=1),
    ]

    outcome = run_round_robin_assignment(students, wishes, places, quotas)

    assert outcome["assignments"] == [
        {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8, "status": "pending"},
        {"id_etudiant": 2, "id_partner_university": 10, "id_semestre": 9, "status": "pending"},
    ]
    assert outcome["final_places"]["global_places"]["10"] == {"S8": 0, "S9": 1}
    assert outcome["final_places"]["specialty_places"]["10"] == {"1_4": 0, "1_5": 0}
    assert outcome["remaining_quotas"] == {1: {8: 1, 9: 0}}
    assert places["global_places"] == {"10": {"S8": 1, "S9": 2}, "20": {"S8": 1, "S9": 1}}


def test_falls_back_when_global_places_are_exhausted() -> None:
    places = {
        "global_places": {"10": {"S8": 0}, "20": {"S8": 1}},
        "specialty_places": {"10": {"1_4": 2}, "20": {"1_4": 2}},
        "stages": [],
    }
    students = [{"id_etudiant": 1, "id_filiere": 1}]
    wishes = [
        {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8},
        {"id_etudiant": 1, "id_partner_university": 20, "id_semestre": 8},
    ]
    quotas = [MobilityQuota(id_filiere=1, id_semestre=8, places=1)]

    outcome = run_round_robin_assignment(students, wishes, places, quotas)

    assert len(outcome["assignments"]) == 1
    assert outcome["assignments"][0]["id_partner_university"] == 20


def test_falls_back_when_specialty_places_are_exhausted() -> None:
    places = {
        "global_places": {"10": {"S8": 2}, "20": {"S8": 2}},
        "specialty_places": {"10": {"1_4": 0}, "20": {"1_4": 1}},
        "stages": [],
    }
    students = [{"id_etudiant": 1, "id_filiere": 1}]
    wishes = [
        {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8},
        {"id_etudiant": 1, "id_partner_university": 20, "id_semestre": 8},
    ]
    quotas = [MobilityQuota(id_filiere=1, id_semestre=8, places=1)]

    outcome = run_round_robin_assignment(students, wishes, places, quotas)

    assert len(outcome["assignments"]) == 1
    assert outcome["assignments"][0]["id_partner_university"] == 20


def test_falls_back_when_filiere_quota_is_exhausted() -> None:
    places = {
        "global_places": {"10": {"S8": 2, "S9": 2}},
        "specialty_places": {"10": {"1_4": 2, "1_5": 2}},
        "stages": [],
    }
    students = [{"id_etudiant": 1, "id_filiere": 1}]
    wishes = [
        {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8},
        {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 9},
    ]
    quotas = [
        MobilityQuota(id_filiere=1, id_semestre=8, places=0),
        MobilityQuota(id_filiere=1, id_semestre=9, places=1),
    ]

    outcome = run_round_robin_assignment(students, wishes, places, quotas)

    assert len(outcome["assignments"]) == 1
    assert outcome["assignments"][0]["id_semestre"] == 9


def test_stage_wish_bypasses_all_limits_and_preserves_stocks() -> None:
    places = {
        "global_places": {"99": {"S8": 0}},
        "specialty_places": {"99": {"1_4": 0}},
        "stages": [99],
    }
    students = [{"id_etudiant": 1, "id_filiere": 1}]
    wishes = [{"id_etudiant": 1, "id_partner_university": 99, "id_semestre": 8}]

    outcome = run_round_robin_assignment(students, wishes, places, mobility_quotas=None)

    assert outcome["assignments"] == [
        {"id_etudiant": 1, "id_partner_university": 99, "id_semestre": 8, "status": "pending"}
    ]
    assert outcome["final_places"]["global_places"]["99"] == {"S8": 0}
    assert outcome["final_places"]["specialty_places"]["99"] == {"1_4": 0}
    assert outcome["remaining_quotas"] == {}


def test_unassigned_students_when_no_wishes_or_all_refused() -> None:
    students = [
        {"id_etudiant": 1, "id_filiere": 1},
        {"id_etudiant": 2, "id_filiere": 1},
    ]
    wishes = [{"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8}]

    outcome = run_round_robin_assignment(students, wishes, places={}, mobility_quotas=[])

    assert outcome["assignments"] == []
    assert outcome["final_places"] == {"global_places": {}, "specialty_places": {}}
    assert outcome["remaining_quotas"] == {}
