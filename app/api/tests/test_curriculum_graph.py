from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import app
from domains.curriculum_graph import (
    add_rows_to_graph,
    group_by_label,
    primary_key,
    routes,
)
from domains.curriculum_graph.queries import GRAPH_QUERIES
from models.request import SQLRequest

OK = 200
PROMO_TO_STATUS = [("LNM_promo", "HAS_STATUT", "LNM_statut")]


def test_primary_key_follows_the_table_naming_convention() -> None:
    assert primary_key("MAQUETTE_module") == "id_module"
    assert primary_key("APC_composante_essentielle") == "id_composante_essentielle"


def test_columns_are_grouped_by_table() -> None:
    row = {
        "LNM_filiere__id_filiere": 1,
        "LNM_filiere__nom_filiere": "IDU",
        "LNM_promo__id_promo": 3,
    }
    assert group_by_label(row) == {
        "LNM_filiere": {"id_filiere": 1, "nom_filiere": "IDU"},
        "LNM_promo": {"id_promo": 3},
    }


def test_rows_become_deduplicated_nodes_and_links() -> None:
    rows = [
        {"LNM_promo__id_promo": 3, "LNM_promo__annee": 4, "LNM_statut__id_statut": 1},
        {"LNM_promo__id_promo": 3, "LNM_promo__annee": 4, "LNM_statut__id_statut": 1},
        {"LNM_promo__id_promo": 5, "LNM_promo__annee": 3, "LNM_statut__id_statut": 1},
    ]
    nodes: dict[str, Any] = {}
    links: dict[str, Any] = {}

    add_rows_to_graph(rows, PROMO_TO_STATUS, nodes, links)

    assert sorted(nodes) == ["LNM_promo:3", "LNM_promo:5", "LNM_statut:1"]
    assert nodes["LNM_promo:3"] == {
        "id": "LNM_promo:3",
        "labels": ["LNM_promo"],
        "properties": {"id_promo": 3, "annee": 4},
    }
    assert sorted(links) == [
        "LNM_promo:3-HAS_STATUT->LNM_statut:1",
        "LNM_promo:5-HAS_STATUT->LNM_statut:1",
    ]
    assert links["LNM_promo:5-HAS_STATUT->LNM_statut:1"]["startNode"] == "LNM_promo:5"


def test_a_row_without_primary_key_makes_no_node() -> None:
    nodes: dict[str, Any] = {}
    links: dict[str, Any] = {}
    add_rows_to_graph([{"LNM_promo__id_promo": None}], PROMO_TO_STATUS, nodes, links)
    assert nodes == {} and links == {}


def test_every_query_is_public_and_read_only() -> None:
    for query in GRAPH_QUERIES.values():
        assert query["request"].lstrip().upper().startswith("SELECT")


def test_the_route_merges_the_rows_of_every_query(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_db_request(requester: object, request: SQLRequest) -> list[dict[str, Any]]:
        assert requester is None  # route anonyme
        assert request.allowedRolesRequester == "anonymous"
        return [{"LNM_promo__id_promo": 3, "LNM_statut__id_statut": 1}]

    monkeypatch.setattr(routes, "db_request", fake_db_request)
    monkeypatch.setattr(
        routes, "GRAPH_QUERIES", {"only": {"request": "SELECT 1", "relationships": PROMO_TO_STATUS}}
    )

    response = TestClient(app).get("/filieres/dags/graph")

    assert response.status_code == OK
    body = response.json()
    assert sorted(node["id"] for node in body["nodes"]) == ["LNM_promo:3", "LNM_statut:1"]
    assert [link["type"] for link in body["relationships"]] == ["HAS_STATUT"]
