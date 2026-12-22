"""Ce que les vues des notes affichent : le rang en toutes lettres et des effectifs."""

from collections.abc import Callable

import pandas as pd
import pytest

from pages.grades import data, student, teacher

PROMO_AVERAGES = [16.0, 12.5, 12.5, 8.0]


class CallbackRecorder:
    """Tient lieu d'application Dash : garde chaque callback sous son nom."""

    def __init__(self) -> None:
        self.callbacks: dict[str, Callable] = {}

    def callback(self, *_args, **_kwargs) -> Callable[[Callable], Callable]:
        def record(function: Callable) -> Callable:
            self.callbacks[function.__name__] = function
            return function

        return record


def _callbacks(module) -> dict[str, Callable]:
    recorder = CallbackRecorder()
    module.register_callbacks(recorder)
    return recorder.callbacks


def _bars(figure) -> dict[int, int]:
    (histogram,) = figure.data
    return {band: count for band, count in zip(histogram.x, histogram.y) if count}


@pytest.mark.parametrize(
    ("own_grade", "expected_text"),
    [(16.0, "Classement : 1er/4"), (12.5, "Classement : 2e/4"), (8.0, "Classement : 4e/4")],
)
def test_a_student_reads_their_rank_and_the_count_per_band(
    monkeypatch: pytest.MonkeyPatch,
    sign_in: Callable[..., None],
    own_grade: float,
    expected_text: str,
) -> None:
    sign_in("etudiant", 7)
    own_grades = pd.DataFrame(
        [
            {
                "id_module": 1,
                "date": "2026-11-01",
                "evaluation": own_grade,
                "assessment_status": "graded",
            }
        ]
    )
    own_averages = {"modules": [{"id_module": 1, "evaluation": own_grade, "is_weighted": True}]}
    averages = pd.DataFrame({"evaluation": PROMO_AVERAGES})
    monkeypatch.setattr(data, "get_notes_eleves", lambda *_: own_grades)
    monkeypatch.setattr(data, "get_student_averages", lambda *_: own_averages)
    monkeypatch.setattr(data, "get_average_notes_promo", lambda *_: averages)

    figure, rank_text = _callbacks(student)["update_graphique"](1, "moyenne", None)

    assert expected_text in rank_text[0]
    assert _bars(figure) == {8: 1, 12: 2, 16: 1}


def test_a_teacher_sees_the_count_of_students_per_band(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("enseignant", 9)
    class_grades = pd.DataFrame(
        {
            "promo": "IDU_4_FISE",
            "nom": "Algorithmique",
            "date": "2026-11-01",
            "id_etudiant": range(len(PROMO_AVERAGES)),
            "etudiant": [f"etudiant {number}" for number in range(len(PROMO_AVERAGES))],
            "evaluation": PROMO_AVERAGES,
            "assessment_status": "graded",
        }
    )
    monkeypatch.setattr(data, "get_data_prof", lambda *_: class_grades)
    monkeypatch.setattr(
        data, "get_teacher_averages", lambda *_: class_grades.assign(is_weighted=True)
    )

    figure, _ = _callbacks(teacher)["update_graphique"]("IDU_4_FISE", "Algorithmique", "moyenne")

    assert _bars(figure) == {8: 1, 12: 2, 16: 1}
