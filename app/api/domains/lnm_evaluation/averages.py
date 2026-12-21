"""Moyennes des notes, en décimal d'un bout à l'autre.

Seules les évaluations notées entrent dans une moyenne : une absence ou une dispense n'est pas un
zéro. Une moyenne est pondérée quand tout ce qu'elle moyenne a son coefficient, simple sinon.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Any

# Six décimales, comme la moyenne que rend la base.
AVERAGE_QUANTUM = Decimal("0.000001")


class AssessmentStatus(StrEnum):
    """État d'une évaluation d'un étudiant ; la base n'accepte une note qu'avec `GRADED`."""

    GRADED = "graded"
    EXCUSED_ABSENCE = "excused_absence"
    UNEXCUSED_ABSENCE = "unexcused_absence"
    EXEMPTED = "exempted"


@dataclass(frozen=True)
class Average:
    value: Decimal
    is_weighted: bool


def compute_average(weighted_grades: Sequence[tuple[Decimal, Decimal | None]]) -> Average:
    """Moyenne de couples (note, coefficient), au moins un ; simple dès qu'un coefficient manque."""
    is_weighted = all(coefficient is not None for _, coefficient in weighted_grades)
    pairs = [
        (grade, coefficient if is_weighted and coefficient is not None else Decimal(1))
        for grade, coefficient in weighted_grades
    ]
    weighted_sum = sum((grade * weight for grade, weight in pairs), Decimal(0))
    total_weight = sum((weight for _, weight in pairs), Decimal(0))
    value = (weighted_sum / total_weight).quantize(AVERAGE_QUANTUM, ROUND_HALF_UP)
    return Average(value, is_weighted)


def to_decimal(stored: Decimal | float | str) -> Decimal:
    """Le décimal de la base ; par son texte si le pilote rend un autre type."""
    return Decimal(str(stored))


def optional_coefficient(stored: Decimal | float | str | None) -> Decimal | None:
    return None if stored is None else to_decimal(stored)


def module_averages(graded_rows: Sequence[dict[str, Any]]) -> dict[tuple[int, int], Average]:
    """Moyenne par (étudiant, module), à partir des évaluations notées.

    Le coefficient manquant d'une seule évaluation du module rend simples les moyennes de tous les
    étudiants de ce module : un rang ne compare pas deux calculs différents.
    """
    grades_by_key: dict[tuple[int, int], list[tuple[Decimal, Decimal | None]]] = defaultdict(list)
    for row in graded_rows:
        is_missing = row["is_coefficient_missing"]
        coefficient = None if is_missing else optional_coefficient(row["coefficient"])
        key = (row["id_etudiant"], row["id_module"])
        grades_by_key[key].append((to_decimal(row["evaluation"]), coefficient))
    return {key: compute_average(grades) for key, grades in grades_by_key.items()}


def learning_unit_averages(
    links: Sequence[dict[str, Any]], averages_by_module: dict[int, Average]
) -> list[dict[str, Any]]:
    """Moyenne de chaque UE, sur ses modules qui en ont une.

    `has_unweighted_module` signale qu'une des moyennes de module reprises est simple.
    """
    links_by_unit: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for link in links:
        if link["id_module"] in averages_by_module:
            links_by_unit[link["id_learning_unit"]].append(link)
    units = []
    for id_learning_unit, unit_links in links_by_unit.items():
        modules = [averages_by_module[link["id_module"]] for link in unit_links]
        unit = compute_average(
            [
                (module.value, optional_coefficient(link["coefficient"]))
                for module, link in zip(modules, unit_links, strict=True)
            ]
        )
        units.append(
            {
                "id_learning_unit": id_learning_unit,
                "learning_unit_code": unit_links[0]["learning_unit_code"],
                "learning_unit_name": unit_links[0]["learning_unit_name"],
                "evaluation": unit.value,
                "is_weighted": unit.is_weighted,
                "has_unweighted_module": not all(module.is_weighted for module in modules),
            }
        )
    return units
