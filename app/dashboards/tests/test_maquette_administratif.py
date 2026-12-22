"""Tests unitaires et callbacks de la page de vérification de maquette (sans réseau)."""

import base64
import json
from collections.abc import Callable
from typing import Any, NoReturn

import dash_bootstrap_components as dbc
import pandas as pd
import pytest
from dash import dash_table, html
from requests import Response
from requests.exceptions import HTTPError

import app_tools
from pages.curriculum import curriculum_data as maquette_tools
from pages.curriculum.staff import callbacks, rendering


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


def _collect_components(node: object, cls: type[Any]) -> list[Any]:
    found: list[Any] = []
    if isinstance(node, cls):
        found.append(node)
    children = getattr(node, "children", None)
    if isinstance(children, list):
        for child in children:
            found.extend(_collect_components(child, cls))
    elif children is not None and not isinstance(children, (str, int, float)):
        found.extend(_collect_components(children, cls))
    return found


def test_upload_valid_and_invalid_maquette() -> None:
    cbs = _Collector()
    callbacks.register_callbacks(cbs)

    b64 = base64.b64encode(json.dumps(rendering.TEMPLATE).encode()).decode()
    records, msg, statuts, annees = cbs.by_name["cb_upload"](
        f"data:application/json;base64,{b64}", "maquette.json"
    )
    assert records is not None and len(records) == 1
    assert isinstance(msg, dbc.Alert) and msg.color == "secondary"
    assert statuts == [{"label": "FISE", "value": "FISE"}]
    assert annees == [{"label": "3", "value": 3}]

    bad_records, bad_msg, bad_statuts, bad_annees = cbs.by_name["cb_upload"](
        "data:application/json;base64,bm90LWpzb24=", "bad.json"
    )
    assert bad_records is None
    assert bad_msg.color == "danger"
    assert bad_statuts == []
    assert bad_annees == []


def test_compare_success_and_403_refusal(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in("administratif")
    cbs = _Collector()
    callbacks.register_callbacks(cbs)

    b64 = base64.b64encode(json.dumps(rendering.TEMPLATE).encode()).decode()
    file_records, *_ = cbs.by_name["cb_upload"](
        f"data:application/json;base64,{b64}", "maquette.json"
    )
    db_df = pd.DataFrame(
        [
            {
                "filiere": "IDU",
                "statut": "FISE",
                "annee": 3,
                "ue_code": "UE503",
                "ue_nom": "Sciences de l'ingénieur IDU1",
                "code_module": "INFO532_IDU",
                "nom_module": "Graphes et Récursivité",
                "hCM": 12.0,
                "hTD": 12.0,
                "hTP": 16.0,
            }
        ]
    )
    data_table_cls = dash_table.DataTable  # type: ignore[attr-defined]
    with monkeypatch.context() as m:
        m.setattr(maquette_tools, "load_maquettes", lambda _t, _f: (db_df, []))
        ok_view = cbs.by_name["cb_compare"](1, file_records, None, None, None)
        assert isinstance(ok_view, html.Div)
        assert len(_collect_components(ok_view, data_table_cls)) == 1
        assert len(_collect_components(ok_view, dbc.Alert)) == 0

    monkeypatch.setattr(app_tools, "get_endpoint", _forbidden_403)
    err_view = cbs.by_name["cb_compare"](1, file_records, None, None, None)
    alerts = _collect_components(err_view, dbc.Alert)
    assert len(alerts) == 1
    assert alerts[0].color == "danger"
    assert len(_collect_components(err_view, data_table_cls)) == 0
