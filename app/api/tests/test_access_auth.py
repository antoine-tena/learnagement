"""L'extraction des droits : toutes les requêtes déclarées, avec des règles lisibles."""

from collections.abc import Callable, Iterator
from typing import Any, cast

import pytest

from models.user import User
from system.access_auth import (
    get_access_auth,
    get_access_auth_tree,
    get_access_auth_tree_sqlglot,
)

COLLECTIONS = frozenset(
    ("lnm_filiere_requests", "curriculum_graph.queries", "student_import.queries", "check")
)

ADMINISTRATIVE = User(
    id=1,
    prenom="Grace",
    nom="Test",
    ExplicitSecondaryK="grace",
    main_role="administratif",
    roles=["administratif"],
)


def role_names(node: dict[str, Any]) -> Iterator[str]:
    if node["type"] == "role":
        yield node["name"]
    for child in node["children"]:
        yield from role_names(child)


def test_the_table_lists_every_collection_with_whole_rules() -> None:
    rows = cast("list[dict[str, str]]", get_access_auth(ADMINISTRATIVE))

    assert COLLECTIONS.issubset(row["fichier"] for row in rows)
    assert "anonymous" in {row["allowed_access"] for row in rows}
    assert all(len(row["allowed_access"]) > 1 for row in rows)


@pytest.mark.parametrize("route", [get_access_auth_tree, get_access_auth_tree_sqlglot])
def test_the_trees_list_every_collection_with_whole_rules(
    route: Callable[[User], dict[str, Any]],
) -> None:
    response = route(ADMINISTRATIVE)

    root = response["data"]
    assert COLLECTIONS.issubset(collection["name"] for collection in root["children"])
    assert all(len(name) > 1 for name in role_names(root))
