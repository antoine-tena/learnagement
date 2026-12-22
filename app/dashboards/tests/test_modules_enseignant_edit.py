"""Tests unitaires et callbacks de la page d'édition des modules enseignant (sans réseau)."""

from collections.abc import Callable
from typing import Any, NoReturn

import pandas as pd
import pytest
from requests import Response
from requests.exceptions import HTTPError

import app_tools
from pages.curriculum import modules_data as modules_tools
from pages.curriculum.modules_teacher_edit import callbacks, callbacks_sequencage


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


def _stub_module_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(callbacks, "update_table_sequencage", lambda *_a: ["sequencage"])
    monkeypatch.setattr(callbacks, "update_table_sequence", lambda *_a: ["sequence"])
    monkeypatch.setattr(callbacks, "update_table_session", lambda *_a: ["session"])
    monkeypatch.setattr(callbacks_sequencage, "update_table_sequencage", lambda *_a: ["sequencage"])
    monkeypatch.setattr(callbacks_sequencage, "update_table_sequence", lambda *_a: ["sequence"])


def test_add_and_remove_sequencage_and_403(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    _stub_module_queries(monkeypatch)
    cbs = _Collector()
    callbacks.register_callbacks_edit(cbs)

    added: list[dict[str, Any]] = []
    monkeypatch.setattr(
        modules_tools, "add_moduleSequencage", lambda _t, payload: added.append(payload)
    )
    row = {"nombre": 2, "type": 1, "duree_h": 1.5, "groupe_type": 3, "intervenant_principal": 9}
    res = cbs.by_name["cb_add_sequencage"](12, [dict(row)], 1)
    assert res == ["sequencage"]
    assert added[0]["id_module"] == 12
    assert added[0]["id_intervenant_principal"] == 9

    monkeypatch.setattr(app_tools, "post_endpoint", _forbidden_403)
    monkeypatch.setattr(
        modules_tools,
        "add_moduleSequencage",
        lambda token, data: app_tools.post_endpoint(
            url="/modules/sequencage", data=data, token=token
        ),
    )
    with pytest.raises(HTTPError, match="Accès refusé"):
        cbs.by_name["cb_add_sequencage"](12, [dict(row)], 1)


def test_change_intervenant_sequence_and_session(
    monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]
) -> None:
    sign_in()
    _stub_module_queries(monkeypatch)
    cbs = _Collector()
    callbacks.register_callbacks_edit(cbs)

    recorded: list[tuple[str, tuple[Any, ...]]] = []
    monkeypatch.setattr(
        modules_tools,
        "set_intervenant_principal_sequence",
        lambda *args: recorded.append(("seq_set", args)),
    )
    monkeypatch.setattr(
        modules_tools,
        "set_intervenant_session",
        lambda *args: recorded.append(("sess_set", args)),
    )

    prev_seq = [{"id_sequence": 5, "nouvel_intervenant": 1}]
    curr_seq = [{"id_sequence": 5, "nouvel_intervenant": 8}]
    seq_res, sess_res = cbs.by_name["cb_change_intervenant_sequence"](prev_seq, curr_seq, 12, 1, 2)
    assert (seq_res, sess_res) == (["sequencage"], ["session"])
    assert recorded[-1] == ("seq_set", ("tok", 12, 5, 8))

    prev_sess = [{"id_session": 7, "nouvel_intervenant": 1}]
    curr_sess = [{"id_session": 7, "nouvel_intervenant": 11}]
    out = cbs.by_name["cb_change_intervenant_session"](prev_sess, curr_sess, 12, 1, 2)
    assert out == ["session"]
    assert recorded[-1] == ("sess_set", ("tok", 12, 7, 11))

    monkeypatch.setattr(app_tools, "patch_endpoint", _forbidden_403)
    monkeypatch.setattr(
        modules_tools,
        "set_intervenant_session",
        lambda token, id_mod, id_sess, id_int: app_tools.patch_endpoint(
            url=f"/modules/{id_mod}/sessions/{id_sess}",
            data={"id_intervenant": id_int},
            token=token,
        ),
    )
    with pytest.raises(HTTPError, match="Accès refusé"):
        cbs.by_name["cb_change_intervenant_session"](prev_sess, curr_sess, 12, 1, 2)


def test_remove_sequencage(monkeypatch: pytest.MonkeyPatch, sign_in: Callable[..., None]) -> None:
    sign_in()
    cbs = _Collector()
    callbacks.register_callbacks_edit(cbs)

    seq_df = pd.DataFrame(
        [
            {
                "id_module_sequencage": 99,
                "nombre": 2,
                "type": "CM",
                "duree_h": 2.0,
                "groupe_type": "Promo",
            }
        ]
    )
    monkeypatch.setattr(modules_tools, "get_moduleSequencageByEnseignantId", lambda _t, _u: seq_df)
    removed: list[tuple[Any, ...]] = []
    monkeypatch.setattr(
        modules_tools, "remove_moduleSequencage", lambda *args: removed.append(args)
    )
    cbs.by_name["cb_remove_sequencag"](
        [{"nombre": 2, "type": "CM", "duree_h": 2.0, "groupe_type": "Promo"}],
        [],
        12,
    )
    assert removed == [("tok", 12, 99)]
