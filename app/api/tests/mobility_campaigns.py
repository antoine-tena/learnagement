"""Campagnes de mobilité tirées au hasard : peu de places, des ex æquo, des stages."""

import random
from dataclasses import dataclass
from typing import Any

from domains.lnm_mobility_assignment.algorithm import run_round_robin_assignment
from domains.lnm_mobility_assignment.queries import sort_students_by_z_score
from domains.lnm_mobility_assignment.schemas import MobilityQuota

SEMESTER_STUDY_YEARS = {8: 4, 9: 5}
PROGRAM_IDS = (1, 2, 3)
UNIVERSITY_IDS = (10, 20, 30, 40, 50)
STAGE_RATIO = 0.15
# Une ligne absente vaut aucune place.
MISSING_ROW_RATIO = 0.1
STUDENT_MAX_COUNT = 14
WISH_MAX_COUNT = 5
# Peu de valeurs, pour que les ex æquo soient fréquents.
Z_SCORES = (-1.0, -0.25, 0.0, 0.0, 0.5, 1.5)
SUBMISSION_DATES = ("2026-11-01", "2026-11-02", "2026-11-03")


Assignments = list[dict[str, Any]]


@dataclass
class Campaign:
    """Ce que l'affectation lit : la forme des requêtes de `queries.py`."""

    students: list[dict[str, Any]]
    wishes: list[dict[str, int]]
    places: dict[str, Any]
    quotas: list[MobilityQuota]


def _is_row_present(rng: random.Random) -> bool:
    return rng.random() >= MISSING_ROW_RATIO


def _draw_specialty_places(rng: random.Random) -> dict[str, int]:
    return {
        f"{id_program}_{study_year}": rng.randint(0, 2)
        for id_program in PROGRAM_IDS
        for study_year in SEMESTER_STUDY_YEARS.values()
        if _is_row_present(rng)
    }


def _draw_places(rng: random.Random) -> dict[str, Any]:
    stages = [university for university in UNIVERSITY_IDS if rng.random() < STAGE_RATIO]
    hosts = [university for university in UNIVERSITY_IDS if university not in stages]
    return {
        "global_places": {
            str(u): {"S8": rng.randint(0, 3), "S9": rng.randint(0, 3)} for u in hosts
        },
        "specialty_places": {str(u): _draw_specialty_places(rng) for u in hosts},
        "stages": stages,
    }


def _draw_quotas(rng: random.Random) -> list[MobilityQuota]:
    return [
        MobilityQuota(id_filiere=id_program, id_semestre=semester, places=rng.randint(0, 3))
        for id_program in PROGRAM_IDS
        for semester in SEMESTER_STUDY_YEARS
        if _is_row_present(rng)
    ]


def _draw_student(rng: random.Random, id_student: int) -> dict[str, Any]:
    return {
        "id_etudiant": id_student,
        "id_filiere": rng.choice(PROGRAM_IDS),
        "z_score": rng.choice(Z_SCORES),
        "submission_date": rng.choice(SUBMISSION_DATES),
    }


def _draw_wishes(rng: random.Random, id_student: int) -> list[dict[str, int]]:
    """Ses vœux, sans doublon, dans l'ordre de priorité."""
    choices = [(u, semester) for u in UNIVERSITY_IDS for semester in SEMESTER_STUDY_YEARS]
    return [
        {"id_etudiant": id_student, "id_partner_university": university, "id_semestre": semester}
        for university, semester in rng.sample(choices, rng.randint(1, WISH_MAX_COUNT))
    ]


def draw_campaign(rng: random.Random) -> Campaign:
    ids = rng.sample(range(1, 100), rng.randint(0, STUDENT_MAX_COUNT))
    return Campaign(
        students=[_draw_student(rng, id_student) for id_student in ids],
        wishes=[wish for id_student in ids for wish in _draw_wishes(rng, id_student)],
        places=_draw_places(rng),
        quotas=_draw_quotas(rng),
    )


def assign(campaign: Campaign) -> dict[str, Any]:
    """Comme le lancement : le tri par note puis date d'envoi, puis l'affectation."""
    students = sort_students_by_z_score(campaign.students)
    return run_round_robin_assignment(students, campaign.wishes, campaign.places, campaign.quotas)
