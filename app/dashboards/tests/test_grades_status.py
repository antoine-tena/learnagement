"""Les états en toutes lettres, la moyenne dite non pondérée, la saisie des coefficients."""

from collections.abc import Callable
from typing import Any

import pandas as pd
import pytest
from requests import Response
from requests.exceptions import HTTPError

import app_tools
from pages.curriculum import module_coefficients
from pages.grades import (
    coefficient_form,
    coefficients,
    data,
    selection,
    student,
    student_averages,
    teacher,
)


class CallbackRecorder:
    """Tient lieu d'application Dash : garde chaque callback sous son nom."""

    def __init__(self) -> None:
        self.by_name: dict[str, Callable[..., Any]] = {}

    def callback(self, *_args: object, **_kwargs: object) -> Callable[..., Any]:
        def record(function: Callable[..., Any]) -> Callable[..., Any]:
            self.by_name[function.__name__] = function
            return function

        return record


def _callbacks(module) -> dict[str, Callable[..., Any]]:
    recorder = CallbackRecorder()
    module.register_callbacks(recorder)
    return recorder.by_name


OWN_GRADES = pd.DataFrame(
    [
        {"id_module": 1, "date": "d1", "evaluation": 12.0, "assessment_status": "graded"},
        {"id_module": 1, "date": "d2", "evaluation": None, "assessment_status": "excused_absence"},
        {"id_module": 2, "date": "d3", "evaluation": None, "assessment_status": "exempted"},
    ]
)


@pytest.fixture(autouse=True)
def signed_in(sign_in: Callable[..., None]) -> None:
    sign_in()


@pytest.fixture
def student_grades(monkeypatch: pytest.MonkeyPatch) -> None:
    averages = {"modules": [{"id_module": 1, "evaluation": 12.0, "is_weighted": False}]}
    monkeypatch.setattr(data, "get_notes_eleves", lambda *_: OWN_GRADES)
    monkeypatch.setattr(data, "get_student_averages", lambda *_: averages)
    monkeypatch.setattr(
        data, "get_average_notes_promo", lambda *_: pd.DataFrame({"evaluation": [12.0, 9.0]})
    )


@pytest.mark.usefixtures("student_grades")
def test_a_student_reads_that_their_average_is_not_weighted() -> None:
    _, text = _callbacks(student)["update_graphique"](1, "moyenne", None)

    assert "Note : 12.00/20" in text[0]
    assert "(moyenne non pondérée)" in text[0]


@pytest.mark.usefixtures("student_grades")
@pytest.mark.parametrize(
    ("module", "assessment", "message"),
    [(1, "d2", "Absent justifié"), (2, "moyenne", "Aucune note : Dispensé")],
)
def test_a_student_reads_their_status_instead_of_a_zero(
    module: int, assessment: str, message: str
) -> None:
    _, text = _callbacks(student)["update_graphique"](module, assessment, None)

    assert text == message


@pytest.mark.usefixtures("student_grades")
def test_the_assessment_list_names_the_status() -> None:
    options = _callbacks(student)["update_controles"](1, None)

    assert [option["label"] for option in options] == [
        "Moyenne",
        "Eval. du d1",
        "Eval. du d2 (Absent justifié)",
    ]


def test_a_teacher_sees_who_has_no_grade_and_why(monkeypatch: pytest.MonkeyPatch) -> None:
    class_grades = pd.DataFrame(
        {
            "promo": "IDU",
            "nom": "Bases",
            "date": "d1",
            "id_etudiant": [1, 2, 3],
            "etudiant": ["Alice", "Bruno", "Chloé"],
            "evaluation": [0.0, None, None],
            "assessment_status": ["graded", "unexcused_absence", "exempted"],
        }
    )
    monkeypatch.setattr(data, "get_data_prof", lambda *_: class_grades)

    _, text = _callbacks(teacher)["update_graphique"]("IDU", "Bases", "d1")

    assert "Moyenne : 0.00/20" in text
    assert "Absent non justifié : Bruno" in text
    assert "Dispensé : Chloé" in text
    plotted = selection.teacher_assessment(class_grades, "d1").promo_grades
    assert plotted.to_dict() == {1: 0.0}


def test_a_teacher_average_comes_from_the_api_with_its_weighting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    averages = pd.DataFrame(
        [{"promo": "IDU", "nom": "Bases", "id_etudiant": 1, "etudiant": "Alice", "evaluation": 14}]
    ).assign(is_weighted=False)
    class_grades = OWN_GRADES.assign(promo="IDU", nom="Bases", id_etudiant=1, etudiant="Alice")
    monkeypatch.setattr(data, "get_data_prof", lambda *_: class_grades)
    monkeypatch.setattr(data, "get_teacher_averages", lambda *_: averages)

    _, text = _callbacks(teacher)["update_graphique"]("IDU", "Bases", "moyenne")

    assert "Moyenne : 14.00/20" in text
    assert "(moyenne non pondérée)" in text


def test_averages_block_says_which_are_weighted() -> None:
    module = {"code_module": "INFO1", "nom": "Bases", "evaluation": 14.0, "is_weighted": True}
    unit = {
        "learning_unit_code": "UE1",
        "learning_unit_name": "Informatique",
        "evaluation": 13.0,
        "is_weighted": False,
    }

    block = student_averages.render_averages({"modules": [module], "learning_units": [unit]})
    lines = [item.children for part in block[1::2] for item in part.children]

    assert lines == [
        "INFO1 Bases : 14.00/20 (moyenne pondérée)",
        "UE1 Informatique : 13.00/20 (moyenne non pondérée)",
    ]


def test_a_coefficient_is_sent_as_typed_text_never_as_a_float(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        app_tools, "patch_endpoint", lambda url, body, _token: sent.append((url, body))
    )
    target = '[1, 2, "2026-10-01T10:00:00"]'

    message = _callbacks(coefficients)["save_assessment_coefficient"](1, target, " 1,5 ")
    _callbacks(module_coefficients)["save_module_coefficient"](1, "[1, 3]", "")

    assert message == "Coefficient enregistré."
    assert [body["coefficient"] for _, body in sent] == ["1.5", None]
    assert sent[0][0].endswith("/modules/1/assessments/coefficient")
    assert sent[1][0].endswith("/modules/1/learning-units/3/coefficient")


@pytest.mark.parametrize(
    ("status_code", "message"),
    [(422, coefficient_form.INVALID_COEFFICIENT_MESSAGE), (403, "Accès refusé")],
)
def test_a_refused_coefficient_is_explained(
    monkeypatch: pytest.MonkeyPatch, status_code: int, message: str
) -> None:
    def refuse(*_args: object) -> None:
        response = Response()
        response.status_code = status_code
        raise HTTPError("refus", response=response)

    monkeypatch.setattr(app_tools, "patch_endpoint", refuse)

    assert message in coefficient_form.save_coefficient("t", "/x", {"coefficient": "0"})
