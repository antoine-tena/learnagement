"""Ce qu'une affectation de mobilité doit garantir, recompté sans rien lire de l'algorithme."""

from collections import Counter
from enum import StrEnum
from typing import Any

from tests.mobility_campaigns import SEMESTER_STUDY_YEARS, Assignments, Campaign

# Un stock : sa nature puis ses clés.
Stock = tuple[str, ...]


class Guarantee(StrEnum):
    CAPACITY = "jamais plus d'affectés que de places ni que de quotas"
    ONE_WISH = "un vœu au plus par étudiant, parmi les siens"
    NO_FREE_WISH_REFUSED = "aucun vœu refusé dont la place et le quota restent libres"


def _wish_stocks(id_program: int, id_university: int, semester: int) -> tuple[Stock, ...]:
    """Les trois stocks qu'un séjour en université consomme."""
    program, university, term = str(id_program), str(id_university), str(semester)
    return (
        ("université", university, term),
        ("filière", university, program, term),
        ("quota", program, term),
    )


def _capacities(campaign: Campaign) -> dict[Stock, int]:
    """Un stock absent de ce dictionnaire ne compte aucune place."""
    semesters = {str(year): str(semester) for semester, year in SEMESTER_STUDY_YEARS.items()}
    capacities: dict[Stock, int] = {}
    for university, places in campaign.places["global_places"].items():
        for semester in SEMESTER_STUDY_YEARS:
            capacities[("université", university, str(semester))] = places[f"S{semester}"]
    for university, rows in campaign.places["specialty_places"].items():
        for row, places_count in rows.items():
            program, study_year = row.split("_")
            capacities[("filière", university, program, semesters[study_year])] = places_count
    for quota in campaign.quotas:
        capacities[("quota", str(quota.id_filiere), str(quota.id_semestre))] = quota.places
    return capacities


def _used_stocks(campaign: Campaign, assignments: Assignments) -> Counter[Stock]:
    programs = {student["id_etudiant"]: student["id_filiere"] for student in campaign.students}
    used: Counter[Stock] = Counter()
    for assignment in assignments:
        university = assignment["id_partner_university"]
        if university not in campaign.places["stages"]:
            program = programs[assignment["id_etudiant"]]
            used.update(_wish_stocks(program, university, assignment["id_semestre"]))
    return used


def _wish_keys(rows: list[dict[str, Any]], id_student: int) -> list[tuple[int, int]]:
    return [
        (row["id_partner_university"], row["id_semestre"])
        for row in rows
        if row["id_etudiant"] == id_student
    ]


def _holds_one_wish_at_most(campaign: Campaign, assignments: Assignments) -> bool:
    holders = Counter(assignment["id_etudiant"] for assignment in assignments)
    return all(
        count == 1
        and set(_wish_keys(assignments, id_student)) <= set(_wish_keys(campaign.wishes, id_student))
        for id_student, count in holders.items()
    )


def _is_free_wish_refused(campaign: Campaign, assignments: Assignments) -> bool:
    """Regarde, pour chaque étudiant, les vœux qu'il préférait à celui obtenu (tous sans lui)."""
    capacities, used = _capacities(campaign), _used_stocks(campaign, assignments)
    for student in campaign.students:
        obtained = _wish_keys(assignments, student["id_etudiant"])[:1]
        for university, semester in _wish_keys(campaign.wishes, student["id_etudiant"]):
            if [(university, semester)] == obtained:
                break
            stocks = _wish_stocks(student["id_filiere"], university, semester)
            is_stage = university in campaign.places["stages"]
            if is_stage or all(used[stock] < capacities.get(stock, 0) for stock in stocks):
                return True
    return False


def broken_guarantees(campaign: Campaign, assignments: Assignments) -> set[Guarantee]:
    capacities = _capacities(campaign)
    broken: set[Guarantee] = set()
    used = _used_stocks(campaign, assignments)
    if any(count > capacities.get(stock, 0) for stock, count in used.items()):
        broken.add(Guarantee.CAPACITY)
    if not _holds_one_wish_at_most(campaign, assignments):
        broken.add(Guarantee.ONE_WISH)
    if _is_free_wish_refused(campaign, assignments):
        broken.add(Guarantee.NO_FREE_WISH_REFUSED)
    return broken
