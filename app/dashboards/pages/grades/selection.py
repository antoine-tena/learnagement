"""Les notes qu'une vue trace : une moyenne de module ou une évaluation.

Seules les évaluations notées se tracent ; les autres se disent avec leur état.
"""

from dataclasses import dataclass, field

import pandas as pd

from . import data as notes_tools
from .status import GRADED_STATUS, UNWEIGHTED_LABEL, status_label

NO_DATA_MESSAGE = "Aucune donnée"
AVERAGE_COLUMNS = {"promo", "nom", "id_etudiant", "etudiant", "evaluation"}


@dataclass
class GradeSelection:
    """`notice` s'ajoute au texte sous le graphique, ou le remplace s'il n'y a rien à tracer.

    `podium` n'est rempli que pour l'enseignant : l'étudiant ne lit pas le nom des autres.
    """

    promo_grades: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    own_grade: float | None = None
    notice: str = ""
    podium: list[str] = field(default_factory=list)


def _ungraded_notice(own_grades: pd.DataFrame) -> str:
    labels = dict.fromkeys(status_label(status) for status in own_grades["assessment_status"])
    return f"Aucune note : {', '.join(labels)}"


def student_average(token, user_id, id_module, own_grades: pd.DataFrame) -> GradeSelection:
    """La moyenne de l'étudiant dans le module, parmi celles de la promo."""
    averages = notes_tools.get_student_averages(token, user_id)
    modules = averages.get("modules", []) if isinstance(averages, dict) else []
    own = next((module for module in modules if module["id_module"] == id_module), None)
    if own is None:
        return GradeSelection(notice=_ungraded_notice(own_grades))
    promo = notes_tools.get_average_notes_promo(token, id_module)
    if promo.empty or "evaluation" not in promo.columns:
        return GradeSelection(notice=NO_DATA_MESSAGE)
    notice = "" if own["is_weighted"] else f"({UNWEIGHTED_LABEL})"
    return GradeSelection(promo["evaluation"].astype(float), float(own["evaluation"]), notice)


def student_assessment(token, id_module, date, own_grades: pd.DataFrame) -> GradeSelection:
    """La note de l'étudiant à une évaluation, parmi celles de la promo."""
    selected = own_grades[own_grades["date"] == date]
    if selected.empty:
        return GradeSelection(notice=NO_DATA_MESSAGE)
    own = selected.iloc[0]
    if own["assessment_status"] != GRADED_STATUS:
        return GradeSelection(notice=status_label(own["assessment_status"]))
    promo = notes_tools.get_data_promo(token, id_module)
    if promo.empty or not {"date", "evaluation"}.issubset(promo.columns):
        return GradeSelection(notice=NO_DATA_MESSAGE)
    grades = promo[promo["date"] == date]["evaluation"].astype(float)
    return GradeSelection(grades, float(own["evaluation"]))


def _class_selection(rows: pd.DataFrame, notice: str) -> GradeSelection:
    students = notes_tools.grades_by_student(rows)
    return GradeSelection(
        students["evaluation"], notice=notice, podium=notes_tools.podium_lines(students)
    )


def teacher_average(token, id_enseignant, promo, module_name) -> GradeSelection:
    """Les moyennes des étudiants d'une promo dans un module."""
    averages = notes_tools.get_teacher_averages(token, id_enseignant)
    if averages.empty or not AVERAGE_COLUMNS.issubset(averages.columns):
        return GradeSelection(notice=NO_DATA_MESSAGE)
    rows = averages[(averages["promo"] == promo) & (averages["nom"] == module_name)]
    notice = "" if rows["is_weighted"].all() else f"({UNWEIGHTED_LABEL})"
    return _class_selection(rows, notice)


def teacher_assessment(module_rows: pd.DataFrame, date) -> GradeSelection:
    """Les notes d'une évaluation, et qui n'en a pas, avec son état."""
    rows = module_rows[module_rows["date"] == date]
    is_graded = rows["assessment_status"] == GRADED_STATUS
    absent = rows[~is_graded]
    notice = "\n".join(
        f"{status_label(status)} : {', '.join(students['etudiant'])}"
        for status, students in absent.groupby("assessment_status")
    )
    return _class_selection(rows[is_graded], notice)
