"""Le graphe des DAG : nœuds et liens, au format d'un graphe Neo4j."""

from typing import Any

from fastapi import APIRouter

from api.dependencies import Rows, db_request
from models.request import SQLRequest

from .queries import GRAPH_ACCESS_RULE, GRAPH_QUERIES, Relationship

router = APIRouter()

COLUMN_SEPARATOR = "__"
type Node = dict[str, Any]
type Link = dict[str, Any]


def primary_key(label: str) -> str:
    """Convention du framework : la table XXXX_name a pour clé primaire id_name."""
    return "id_" + label.split("_", 1)[1]


def group_by_label(row: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """{'LNM_filiere__nom_filiere': 'IDU'} devient {'LNM_filiere': {'nom_filiere': 'IDU'}}."""
    grouped: dict[str, dict[str, Any]] = {}
    for key, value in row.items():
        label, column = key.split(COLUMN_SEPARATOR, 1)
        grouped.setdefault(label, {})[column] = value
    return grouped


def add_nodes(row: dict[str, Any], nodes: dict[str, Node]) -> dict[str, str]:
    """Ajoute les nœuds d'une ligne, fusionnés par id ; rend l'id de chaque étiquette."""
    node_ids: dict[str, str] = {}
    for label, properties in group_by_label(row).items():
        primary_key_value = properties.get(primary_key(label))
        if primary_key_value is None:
            continue
        node_id = f"{label}:{primary_key_value}"
        node_ids[label] = node_id
        node = nodes.setdefault(node_id, {"id": node_id, "labels": [label], "properties": {}})
        node["properties"].update(properties)  # un nœud peut venir de plusieurs requêtes
    return node_ids


def add_links(
    relationships: list[Relationship], node_ids: dict[str, str], links: dict[str, Link]
) -> None:
    for source, link_type, target in relationships:
        if source in node_ids and target in node_ids:
            link_id = f"{node_ids[source]}-{link_type}->{node_ids[target]}"
            links.setdefault(
                link_id,
                {
                    "id": link_id,
                    "type": link_type,
                    "startNode": node_ids[source],
                    "endNode": node_ids[target],
                    "properties": {},
                },
            )


def add_rows_to_graph(
    rows: Rows,
    relationships: list[Relationship],
    nodes: dict[str, Node],
    links: dict[str, Link],
) -> None:
    """Fusionne les lignes d'une requête dans les nœuds et les liens, dédoublonnés par id."""
    for row in rows:
        add_links(relationships, add_nodes(row, nodes), links)


@router.get(
    "/filieres/dags/graph",
    tags=["anonymous", "filiere", "graph"],
    summary="DAGs graph",
    description="Return the DAGs as a Neo4j-compatible graph (nodes + relationships)",
    response_model=None,
)
def get_dags_graph() -> dict[str, list[Node] | list[Link]]:
    nodes: dict[str, Node] = {}
    links: dict[str, Link] = {}
    for query in GRAPH_QUERIES.values():
        rows = db_request(
            None, SQLRequest(request=query["request"], allowedRolesRequester=GRAPH_ACCESS_RULE)
        )
        add_rows_to_graph(rows, query["relationships"], nodes, links)
    return {"nodes": list(nodes.values()), "relationships": list(links.values())}
