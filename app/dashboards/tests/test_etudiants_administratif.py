"""Tests unitaires et callbacks de la page d'ajout d'étudiants (sans réseau)."""

import base64
import json
from collections.abc import Callable
from typing import Any, NoReturn

import dash_bootstrap_components as dbc
import pandas as pd
import pytest
from dash import no_update
from requests import Response
from requests.exceptions import HTTPError

import app_tools
from pages.people import data as etudiants_tools
from pages.people.staff import callbacks, handlers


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


def _alert_text(component: object) -> str:
    if isinstance(component, str):
        return component
    children = getattr(component, "children", None)
    if isinstance(children, str):
        return children
    if isinstance(children, list):
        return " ".join(_alert_text(c) for c in children)
    return _alert_text(children) if children is not None else ""


def test_update_options_and_upload() -> None:
    cbs = _Collector()
    callbacks.register_callbacks(cbs)

    payload = {
        "schema_version": "1.0",
        "promo": "IDU4",
        "etudiants": [{"nom": "A", "prenom": "B", "mail": "a@b.fr"}],
    }
    b64 = base64.b64encode(json.dumps(payload).encode()).decode()
    data, preview, msg = cbs.by_name["cb_upload"](
        f"data:application/json;base64,{b64}", "etudiants.json"
    )
    assert data == payload
    assert len(preview) == 1
    assert isinstance(msg, dbc.Alert)
    assert msg.color == "secondary"

    bad_data, bad_preview, bad_msg = handlers.handle_upload(
        "data:application/json;base64,bm90LWpzb24=", "bad.json"
    )
    assert bad_data is None
    assert bad_preview == []
    assert bad_msg.color == "danger"


def test_add_single_success_and_403_refusal(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("administratif")
    cbs = _Collector()
    callbacks.register_callbacks(cbs)

    with monkeypatch.context() as m:
        m.setattr(
            etudiants_tools,
            "add_student",
            lambda *_a: ({"committed": True, "errors": []}, []),
        )
        msg_ok, nom, prenom, mail = cbs.by_name["cb_add_single"](
            1, "Dupont", "Alice", "a@usmb.fr", 5
        )
        assert msg_ok.color == "success"
        assert "créé" in _alert_text(msg_ok)
        assert (nom, prenom, mail) == ("", "", "")

    monkeypatch.setattr(app_tools, "post_endpoint", _forbidden_403)
    msg_403, nom_403, prenom_403, mail_403 = cbs.by_name["cb_add_single"](
        1, "Dupont", "Alice", "a@usmb.fr", 5
    )
    assert msg_403.color == "danger"
    assert "Accès refusé" in _alert_text(msg_403)
    assert "créé" not in _alert_text(msg_403)
    assert (nom_403, prenom_403, mail_403) == (no_update, no_update, no_update)


def test_import_dry_run_commit_and_403_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"etudiants": [{"nom": "Dupont", "prenom": "Alice", "mail": "a@usmb.fr"}]}

    with monkeypatch.context() as m:
        m.setattr(
            etudiants_tools,
            "import_students",
            lambda *_a: (
                {"dry_run": True, "creatable": 1, "total": 1, "skipped": [], "errors": []},
                [],
            ),
        )
        res_dry = handlers.handle_import("tok", payload, 5, [], True)
        assert "Simulation" in _alert_text(res_dry)

    monkeypatch.setattr(app_tools, "post_endpoint", _forbidden_403)
    res_403 = handlers.handle_import("tok", payload, 5, [], False)
    assert isinstance(res_403, dbc.Alert)
    assert res_403.color == "danger"
    assert "Accès refusé" in _alert_text(res_403)
    assert "créé" not in _alert_text(res_403)


def test_get_promo_options(monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]) -> None:
    sign_in("administratif")
    monkeypatch.setattr(
        app_tools,
        "get_promos",
        lambda _t: pd.DataFrame([{"id_promo": 2, "promo": "Z"}, {"id_promo": 1, "promo": "A"}]),
    )
    cbs = _Collector()
    callbacks.register_callbacks(cbs)
    opts1, opts2 = cbs.by_name["update_options"](None)
    assert opts1 == [{"label": "A", "value": 1}, {"label": "Z", "value": 2}]
    assert opts2 == opts1
