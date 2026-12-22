"""Vue enseignant des notes : deux étudiants de même nom restent deux, et le podium les montre."""

from collections.abc import Callable

import pandas as pd
import pytest
from test_grades_views import _bars, _callbacks

from pages.grades import data, teacher

PROMO, MODULE, DATE = "IDU_4_FISE", "Algorithmique", "2026-11-01"


def class_grades(*students: tuple[int, str, float | None]) -> pd.DataFrame:
    rows = [
        {"id_etudiant": number, "etudiant": name, "evaluation": grade}
        for number, name, grade in students
    ]
    grades = pd.DataFrame(rows)
    status = ["graded" if grade is not None else "exempted" for *_, grade in students]
    return grades.assign(promo=PROMO, nom=MODULE, date=DATE, assessment_status=status)


def teacher_view(
    monkeypatch: pytest.MonkeyPatch, grades: pd.DataFrame, assessment: str = "moyenne"
) -> tuple:
    monkeypatch.setattr(data, "get_data_prof", lambda *_: grades)
    averages = grades.dropna(subset=["evaluation"]).assign(is_weighted=True)
    monkeypatch.setattr(data, "get_teacher_averages", lambda *_: averages)
    return _callbacks(teacher)["update_graphique"](PROMO, MODULE, assessment)


@pytest.mark.parametrize("assessment", ["moyenne", DATE])
def test_two_students_of_the_same_name_keep_their_own_grades(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None], assessment: str
) -> None:
    sign_in()
    grades = class_grades((11, "Martin Camille", 16.0), (12, "Martin Camille", 8.0))

    figure, text = teacher_view(monkeypatch, grades, assessment)

    assert _bars(figure) == {8: 1, 16: 1}
    assert "1er : Martin Camille (n° 11), 16.00/20" in text
    assert "2e : Martin Camille (n° 12), 8.00/20" in text


def test_the_podium_shows_the_first_three_ranks_and_ties(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    grades = class_grades(
        (1, "Ada Fictive", 10.0),
        (2, "Bob Fictif", 16.0),
        (3, "Cleo Fictive", 14.0),
        (4, "Dan Fictif", 14.0),
        (5, "Eve Fictive", 8.0),
    )

    _figure, text = teacher_view(monkeypatch, grades)

    assert text.split("Podium :\n")[1].splitlines() == [
        "1er : Bob Fictif, 16.00/20",
        "2e : Cleo Fictive, 14.00/20",
        "2e : Dan Fictif, 14.00/20",
    ]


def test_without_any_grade_there_is_no_podium(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()

    figure, text = teacher_view(monkeypatch, class_grades((1, "Ada Fictive", None)))

    assert text == "Aucune donnée"
    assert figure.layout.title.text == "Aucune donnée"
