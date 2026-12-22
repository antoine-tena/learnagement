"""Tests unitaires et callbacks de la page de gestion des stages (sans réseau)."""

from collections.abc import Callable
from typing import Any, NoReturn

import pandas as pd
import pytest
from dash.exceptions import PreventUpdate
from requests import Response
from requests.exceptions import HTTPError

import app_tools
from pages.internships import data as stages_tools
from pages.internships.staff import callbacks


class _Collector:
    def __init__(self) -> None:
        self.by_name: dict[str, Callable[..., Any]] = {}

    def callback(
        self, *_args: object, **_kwargs: object
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.by_name[fn.__name__] = fn
            return fn

        return decorator


def _forbidden_403(*_args: object, **_kwargs: object) -> NoReturn:
    resp = Response()
    resp.status_code = 403
    raise HTTPError("Accès refusé - L'utilisateur n'a pas le rôle requis", response=resp)


def _stub_stage_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(callbacks, "update_pie_chart", lambda *_a: "pie")
    monkeypatch.setattr(callbacks, "update_table_stages_with_supervisor", lambda *_a: ["with"])
    monkeypatch.setattr(
        callbacks, "update_table_stages_without_supervisor", lambda *_a: ["without"]
    )
    monkeypatch.setattr(
        callbacks, "update_table_students_without_internship", lambda *_a: ["students"]
    )


def test_save_stage_success_and_403_refusal(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("administratif")
    _stub_stage_queries(monkeypatch)
    cbs = _Collector()
    callbacks.register_callbacks(cbs)
    save_stage = cbs.by_name["save_stage"]

    monkeypatch.setattr(app_tools, "post_endpoint", lambda **_kw: None)
    status_ok, pie, with_sup, without_sup, no_stage = save_stage(
        1,
        "IDU4",
        "Acme",
        None,
        "Stage",
        "Mission",
        "Annecy",
        "2026-02-01",
        "2026-06-01",
        10,
        2,
    )
    assert status_ok == "Data saved successfully"
    assert (pie, with_sup, without_sup, no_stage) == (["pie"], ["with"], ["without"], ["students"])

    monkeypatch.setattr(app_tools, "post_endpoint", _forbidden_403)
    status_403, *_ = save_stage(
        1,
        "IDU4",
        "Acme",
        None,
        "Stage",
        "Mission",
        "Annecy",
        "2026-02-01",
        "2026-06-01",
        10,
        2,
    )
    assert "Accès refusé" in status_403
    assert "Data saved successfully" not in status_403

    with pytest.raises(PreventUpdate):
        save_stage(
            1,
            "IDU4",
            None,
            None,
            "Stage",
            "Mission",
            "Annecy",
            "2026-02-01",
            "2026-06-01",
            10,
            2,
        )


def test_supervisor_assignment_and_removal(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("administratif")
    _stub_stage_queries(monkeypatch)
    cbs = _Collector()
    callbacks.register_callbacks(cbs)

    calls: list[tuple[str, tuple[object, ...]]] = []

    def _record_set(*args: object) -> None:
        calls.append(("set", args))

    def _record_remove(*args: object) -> None:
        calls.append(("remove", args))

    monkeypatch.setattr(stages_tools, "set_internship_supervisor", _record_set)
    monkeypatch.setattr(stages_tools, "remove_stage", _record_remove)

    prev = [{"id_etudiant": 1, "id_stage": 10, "nouveau_tuteur": None}]
    curr = [{"id_etudiant": 1, "id_stage": 10, "nouveau_tuteur": 7}]
    cbs.by_name["cb_set_internship_supervisor"](prev, curr, "IDU4")
    assert calls[-1] == ("set", ("tok", 1, 10, 7))

    cbs.by_name["cb_set_internship_supervisor"](prev, [], "IDU4")
    assert calls[-1] == ("remove", ("tok", 1, 10))

    monkeypatch.setattr(app_tools, "patch_endpoint", _forbidden_403)
    monkeypatch.setattr(
        stages_tools,
        "set_internship_supervisor",
        lambda token, id_et, id_st, sup: app_tools.patch_endpoint(
            url=f"/etudiants/{id_et}/stages/{id_st}", data={"id_enseignant": sup}, token=token
        ),
    )
    with pytest.raises(HTTPError):
        cbs.by_name["cb_reset_internship_supervisor"](prev, curr, "IDU4")


def test_a_taken_start_date_is_said_and_stays_on_the_button(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refused(**_kwargs: object) -> NoReturn:
        response = Response()
        response.status_code = 409
        raise HTTPError("409 Client Error: Conflict for url: https://api", response=response)

    monkeypatch.setattr(app_tools, "post_endpoint", refused)
    status = stages_tools.add_stage(
        "tok", "Acme", "Stage", "Mission", "Annecy", "2026-02-01", "2026-06-01", 10, 2
    )
    cbs = _Collector()
    callbacks.register_callbacks(cbs)

    assert status == "Cet étudiant a déjà un stage qui commence à cette date."
    with pytest.raises(PreventUpdate):
        cbs.by_name["button_text"](status)


def test_stages_with_and_without_supervisor_ignore_the_other_empty_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = pd.DataFrame(
        [
            {"id_etudiant": 1, "id_stage": 10.0, "id_enseignant": 7.0, "description": None},
            {"id_etudiant": 2, "id_stage": 11.0, "id_enseignant": None, "description": "d"},
            {"id_etudiant": 3, "id_stage": None, "id_enseignant": None, "description": None},
        ]
    )
    monkeypatch.setattr(app_tools, "get_endpoint", lambda **_kw: rows)

    supervised = stages_tools.get_stages_with_supervisorId("tok")
    unsupervised = stages_tools.get_stages_without_supervisorId("tok")

    assert supervised["id_etudiant"].tolist() == [1]
    assert unsupervised["id_etudiant"].tolist() == [2]


def test_no_internship_row_at_all_gives_empty_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_tools, "get_endpoint", lambda **_kw: pd.DataFrame())

    assert stages_tools.get_stages_with_supervisorId("tok").empty
    assert stages_tools.get_stages_without_supervisorId("tok").empty
