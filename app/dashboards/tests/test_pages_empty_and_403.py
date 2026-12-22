"""Reproduit les réponses vides et les refus 403 sur chaque page Dash corrigée."""

from collections.abc import Callable
from typing import Any, NoReturn

import pandas as pd
import plotly.graph_objects as go
import pytest
from requests import Response
from requests.exceptions import HTTPError

import app_tools


class CallbackCollector:
    """Enregistre les callbacks Dash sans démarrer de serveur."""

    def __init__(self) -> None:
        self.by_name: dict[str, Callable[..., Any]] = {}

    def callback(
        self, *_args: object, **_kwargs: object
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.by_name[fn.__name__] = fn
            return fn

        return decorator


def forbidden_error(*_args: object, **_kwargs: object) -> NoReturn:
    resp = Response()
    resp.status_code = 403
    raise HTTPError("Accès refusé", response=resp)


def empty_df(*_args: object, **_kwargs: object) -> pd.DataFrame:
    return pd.DataFrame()


def collect(register_fn: Callable[[CallbackCollector], None]) -> dict[str, Callable[..., Any]]:
    collector = CallbackCollector()
    register_fn(collector)
    return collector.by_name


def test_competencies_student_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("etudiant")
    from pages.competencies import data as competences_tools, student as competences

    cbs = collect(competences.register_callbacks)

    monkeypatch.setattr(
        competences_tools, "get_evaluation_apprentissage_critique_by_studentId", empty_df
    )
    fig = cbs["create_spyder"](None)
    assert isinstance(fig, go.Figure)
    assert "Aucune donnée" in fig.layout.title.text

    monkeypatch.setattr(
        competences_tools, "get_evaluation_apprentissage_critique_by_studentId", forbidden_error
    )
    fig_403 = cbs["create_spyder"](None)
    assert "Accès refusé" in fig_403.layout.title.text
    fig_click_403 = cbs["update_chart"]({"points": [{"theta": "C1"}]}, None)
    assert "Accès refusé" in fig_click_403.layout.title.text


def test_grades_student_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("etudiant")
    from pages.grades import data as notes_tools, student as notes_etudiant

    cbs = collect(notes_etudiant.register_callbacks)

    monkeypatch.setattr(notes_tools, "get_modules_byIdEtudiant", empty_df)
    monkeypatch.setattr(notes_tools, "get_notes_eleves", empty_df)
    assert cbs["update_choix_matiere_eleve"](None) == []
    assert cbs["update_controles"](10, None) == [{"label": "Moyenne", "value": "moyenne"}]
    fig, msg = cbs["update_graphique"](10, "moyenne", None)
    assert "Aucune donnée" in fig.layout.title.text
    assert msg == "Aucune donnée"

    monkeypatch.setattr(notes_tools, "get_modules_byIdEtudiant", forbidden_error)
    monkeypatch.setattr(notes_tools, "get_notes_eleves", forbidden_error)
    assert cbs["update_choix_matiere_eleve"](None) == []
    fig_403, msg_403 = cbs["update_graphique"](10, "moyenne", None)
    assert "Accès refusé" in fig_403.layout.title.text
    assert "Accès refusé" in msg_403


def test_grades_teacher_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    from pages.grades import data as notes_tools, teacher as notes_enseignant

    cbs = collect(notes_enseignant.register_callbacks)

    monkeypatch.setattr(notes_tools, "get_data_prof", empty_df)
    assert cbs["update_options_promo_prof"](None) == []
    assert cbs["update_matiere"]("IDU_4") == (None, [])
    fig, msg = cbs["update_graphique"]("IDU_4", "Algo", "moyenne")
    assert "Aucune donnée" in fig.layout.title.text
    assert msg == "Aucune donnée"

    monkeypatch.setattr(notes_tools, "get_data_prof", forbidden_error)
    assert cbs["update_options_promo_prof"](None) == []
    fig_403, msg_403 = cbs["update_graphique"]("IDU_4", "Algo", "moyenne")
    assert "Accès refusé" in fig_403.layout.title.text
    assert "Accès refusé" in msg_403


def test_curriculum_dependencies_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    from pages import dependances_new
    from pages.curriculum import (
        dependencies as dependances,
        dependencies_data as dependances_tools,
        modules_data as modules_tools,
    )

    cbs11 = collect(dependances.register_callbacks)
    cbs11_new = collect(dependances_new.register_callbacks)

    monkeypatch.setattr(modules_tools, "get_moduleByEnseignantId", empty_df)
    assert cbs11["update_filter_sequencage_option"](None) == []
    assert cbs11_new["update_app11_new_filtre_module_option"](None) == []

    monkeypatch.setattr(modules_tools, "get_moduleByEnseignantId", forbidden_error)
    assert cbs11["update_filter_sequencage_option"](None) == []
    assert cbs11_new["update_app11_new_filtre_module_option"](None) == []

    monkeypatch.setattr(dependances_tools, "get_list_dependance_by_idModule", empty_df)
    assert "Aucune donnée" in cbs11["update_graph"](1).layout.title.text

    monkeypatch.setattr(
        dependances_tools,
        "get_list_dependance_by_idModule",
        lambda *_a, **_kw: pd.DataFrame([{"id_sequence_prev": 1, "id_sequence_next": 2}]),
    )
    monkeypatch.setattr(dependances_tools, "get_list_sequence_dependance_by_idModule", empty_df)
    assert "Aucune donnée" in cbs11["update_graph"](1).layout.title.text

    monkeypatch.setattr(dependances_tools, "get_list_dependance_by_idModule", empty_df)
    assert cbs11_new["update_graph"](1) == ([], [], [], "Aucune donnée")

    monkeypatch.setattr(dependances_tools, "get_list_dependance_by_idModule", forbidden_error)
    monkeypatch.setattr(
        dependances_tools, "get_list_sequence_dependance_by_idModule", forbidden_error
    )
    assert "Accès refusé" in cbs11["update_graph"](1).layout.title.text
    nodes, edges, prev, msg = cbs11_new["update_graph"](1)
    assert (nodes, edges, prev) == ([], [], [])
    assert "Accès refusé" in msg


def test_curriculum_modules_teacher_view_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    from pages.curriculum import (
        modules_data as modules_tools,
        modules_teacher_view as modules_enseignant_view,
    )

    cbs = collect(modules_enseignant_view.register_callbacks_view)

    monkeypatch.setattr(modules_tools, "get_moduleByEnseignantId", empty_df)
    monkeypatch.setattr(modules_tools, "get_moduleByIntervenantId", empty_df)
    assert cbs["update_options"](None) == [{"label": "Tous les semestres", "value": "all"}]
    assert "Aucune donnée" in str(cbs["update_table_modules"]("all"))
    assert "Aucune donnée" in str(cbs["update_table_intervenants"]("all"))
    assert "Aucune donnée" in str(cbs["update_table_interventions_summary"]("all"))
    assert "Aucune donnée" in str(cbs["update_table_interventions"]("all"))

    monkeypatch.setattr(modules_tools, "get_moduleByEnseignantId", forbidden_error)
    monkeypatch.setattr(modules_tools, "get_moduleByIntervenantId", forbidden_error)
    assert "Accès refusé" in str(cbs["update_table_modules"]("all"))
    assert "Accès refusé" in str(cbs["update_table_interventions"]("all"))


def test_attendance_staff_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("administratif")
    from pages.attendance import data as absences_tools, staff as absences_administratif

    cbs = collect(absences_administratif.register_callbacks)

    monkeypatch.setattr(absences_tools, "get_absences", empty_df)
    assert "Aucune donnée" in str(cbs["update_table_abs"](None))

    monkeypatch.setattr(absences_tools, "get_absences", forbidden_error)
    assert "Accès refusé" in str(cbs["update_table_abs"](None))


def test_internships_staff_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("administratif")
    from pages.internships import data as stages_tools
    from pages.internships.staff import callbacks, queries

    cbs = collect(callbacks.register_callbacks)

    monkeypatch.setattr(app_tools, "get_promos", empty_df)
    monkeypatch.setattr(app_tools, "get_enseignants", empty_df)
    monkeypatch.setattr(stages_tools, "get_stages_with_supervisorId", empty_df)
    monkeypatch.setattr(stages_tools, "get_stages_without_supervisorId", empty_df)
    monkeypatch.setattr(stages_tools, "get_students_without_stage", empty_df)
    assert cbs["update_options"](None) == ([], [], [], [])
    assert "Aucune donnée" in str(queries.update_table_stages_with_supervisor(None, "tok"))
    assert "Aucune donnée" in str(queries.update_table_students_without_internship(None, "tok"))
    assert "Aucune donnée" in str(queries.update_pie_chart("tok"))

    monkeypatch.setattr(stages_tools, "get_stages_with_supervisorId", lambda *_a, **_kw: None)
    monkeypatch.setattr(stages_tools, "get_stages_without_supervisorId", lambda *_a, **_kw: None)
    monkeypatch.setattr(stages_tools, "get_students_without_stage", lambda *_a, **_kw: None)
    assert queries.get_entreprises("tok") == []
    assert "Aucune donnée" in str(queries.update_table_stages_with_supervisor(None, "tok"))
    assert "Aucune donnée" in str(queries.update_pie_chart("tok"))

    monkeypatch.setattr(stages_tools, "get_stages_with_supervisorId", forbidden_error)
    monkeypatch.setattr(stages_tools, "get_stages_without_supervisorId", forbidden_error)
    monkeypatch.setattr(stages_tools, "get_students_without_stage", forbidden_error)
    assert "Accès refusé" in str(queries.update_table_stages_with_supervisor(None, "tok"))
    assert "Accès refusé" in str(queries.update_pie_chart("tok"))


def test_apc_hub_kpi_and_competence_ac_empty_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    from apc_dash import kpi
    from apc_dash.competence_ac import queries as ac_queries

    cbs_kpi = collect(kpi.register_callbacks)

    monkeypatch.setattr(kpi, "get_endpoint", lambda *_a, **_kw: {})
    assert cbs_kpi["update_cards"](None) == ("Aucune donnée", 0, 0, 0)

    monkeypatch.setattr(kpi, "get_endpoint", forbidden_error)
    cards_403 = cbs_kpi["update_cards"](None)
    assert "Accès refusé" in str(cards_403[0])

    monkeypatch.setattr(ac_queries, "get_endpoint", empty_df)
    _, fig, opts, val = ac_queries.load_competence_graph_data(
        "tok", "/competence_ac/", "id", "lbl", "nb", "Titre"
    )
    assert fig["layout"]["title"] == "Aucune donnée"
    assert (opts, val) == ([], None)

    monkeypatch.setattr(ac_queries, "get_endpoint", forbidden_error)
    _, fig_403, _, _ = ac_queries.load_competence_graph_data(
        "tok", "/competence_ac/", "id", "lbl", "nb", "Titre"
    )
    assert "Accès refusé" in fig_403["layout"]["title"]
