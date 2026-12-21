"""Tests des réponses vides et des refus 403 des sous-pages APC (learnagement#T-78)."""

from collections.abc import Callable
from typing import Any, NoReturn

import pandas as pd
import pytest
from requests import Response
from requests.exceptions import HTTPError


class _CallbackCollector:
    def __init__(self) -> None:
        self.by_name: dict[str, Callable[..., Any]] = {}

    def callback(
        self, *_args: object, **_kwargs: object
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.by_name[fn.__name__] = fn
            return fn

        return decorator


def _collect(register_fn: Callable[[_CallbackCollector], None]) -> dict[str, Callable[..., Any]]:
    collector = _CallbackCollector()
    register_fn(collector)
    return collector.by_name


def _forbidden_403(*_args: object, **_kwargs: object) -> NoReturn:
    resp = Response()
    resp.status_code = 403
    raise HTTPError("Accès refusé", response=resp)


def _empty_df(*_args: object, **_kwargs: object) -> pd.DataFrame:
    return pd.DataFrame()


def test_competence_ac_filtered_empty_and_missing_cols(monkeypatch: pytest.MonkeyPatch) -> None:
    from apc_dash.apc20_competence_ac import queries as ac_queries

    bad_df = pd.DataFrame(
        [{"code_competence": "   ", "libelle_competence": "X", "id": None, "lbl": "Y"}]
    )
    monkeypatch.setattr(ac_queries, "get_endpoint", lambda *_a, **_kw: bad_df)
    _, fig, opts, val = ac_queries.load_competence_graph_data(
        "tok", "/competence_ac/", "id", "lbl", "nb", "Titre"
    )
    assert fig["layout"]["title"] == "Aucune donnée"
    assert (opts, val) == ([], None)
    assert ac_queries.build_detail_list("C1", [{"autre": 1}], "id", "lbl", "AC", "Vide") == (
        "Aucune donnée disponible"
    )


def test_poids_modules_empty_and_403(monkeypatch: pytest.MonkeyPatch) -> None:
    from apc_dash import apc20_poids_modules

    cbs = _collect(apc20_poids_modules.register_poids_modules_callbacks)

    monkeypatch.setattr(apc20_poids_modules, "get_endpoint", _empty_df)
    assert (
        "Aucune donnée"
        in cbs["update_graph"]("/enseignant/apc20_hub/poids", "tok").layout.title.text
    )

    monkeypatch.setattr(apc20_poids_modules, "get_endpoint", _forbidden_403)
    assert (
        "Accès refusé"
        in cbs["update_graph"]("/enseignant/apc20_hub/poids", "tok").layout.title.text
    )


def test_ens_loader_and_subpages_empty_and_403(monkeypatch: pytest.MonkeyPatch) -> None:
    from apc_dash import apc20_ens_couverture, apc20_ens_data_loader
    from apc_dash.apc20_ens_contribution import callbacks as contrib_cb
    from apc_dash.apc20_ens_fiche_module import callbacks as fiche_cb
    from apc_dash.apc20_ens_reseau_gaps import queries as reseau_q, queries_gaps

    loader_cbs = _collect(apc20_ens_data_loader.register_ens_data_loader)
    couv_cbs = _collect(apc20_ens_couverture.register_callbacks)
    fiche_cbs = _collect(fiche_cb.register_callbacks)
    contrib_cbs = _collect(contrib_cb.register_callbacks)

    for fn_name in (
        "get_apc_competences",
        "get_apc_niveaux",
        "get_apc_apprentissages",
        "get_apc_ac_modules",
        "get_apc_modules",
        "get_apc_composantes",
    ):
        monkeypatch.setattr(apc20_ens_data_loader, fn_name, _empty_df)
    assert loader_cbs["load_ens_data"]("tok") is None

    monkeypatch.setattr(apc20_ens_data_loader, "get_apc_competences", _forbidden_403)
    error_store = loader_cbs["load_ens_data"]("tok")
    assert isinstance(error_store, dict) and "Accès refusé" in error_store["error"]

    assert "Aucune donnée" in str(couv_cbs["update_couverture"]("C1", None))
    assert "Accès refusé" in str(couv_cbs["update_couverture"]("C1", error_store))
    assert "Aucune donnée" in str(fiche_cbs["update_fiche"]("1", None))
    assert "Accès refusé" in str(fiche_cbs["update_fiche"]("1", error_store))
    assert "Aucune donnée" in str(contrib_cbs["update_contribution"](["1"], None))
    assert "Accès refusé" in str(contrib_cbs["update_contribution"](["1"], error_store))
    assert "Aucune donnée" in str(reseau_q.build_reseau_figure(["C1"], None, None))
    assert "Accès refusé" in str(reseau_q.build_reseau_figure(["C1"], error_store, None))
    assert "Aucune donnée" in str(queries_gaps.build_gaps_panels(None))
    assert "Accès refusé" in str(queries_gaps.build_gaps_panels(error_store))
