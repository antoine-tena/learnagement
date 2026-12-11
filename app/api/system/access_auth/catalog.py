"""Toutes les requêtes déclarées, avec leur règle d'accès en libellés lisibles."""

import inspect
from typing import Any

from access_control.rules import export_rules
from system.tools import get_all_requests

# Dans cet ordre : une collection importée par un domaine garde le nom de son module d'origine
QUERY_PACKAGES = ("repositories", "domains", "system")

# {nom de la requête: requête}, comme un module les déclare
type Queries = dict[str, dict[str, Any]]


def rule_labels(rule: object) -> list[str]:
    """Une règle d'accès (texte, liste, dictionnaire ou fonction) en liste de libellés."""
    if isinstance(rule, str):
        return [rule]
    if isinstance(rule, dict):
        return [f"{key}: {getattr(value, '__name__', value)}" for key, value in rule.items()]
    if callable(rule):
        return ["".join(inspect.getsource(rule).strip().split(":")[1:]).strip()]
    return [str(role) for role in rule] if isinstance(rule, list) else []


def with_rule_labels(queries: Queries) -> Queries:
    labelled: Queries = {}
    for name, query in queries.items():
        labels = rule_labels(query.get("allowedRolesRequester", []))
        labelled[name] = query | {"allowedRolesRequester": labels}
    return labelled


def declared_queries() -> dict[str, Queries]:
    """{module: ses requêtes}, chaque collection une seule fois."""
    collections: dict[str, Queries] = {}
    listed: list[Queries] = []
    for package_name in QUERY_PACKAGES:
        for module_name, queries in get_all_requests(package_name).items():
            if not any(queries is other for other in listed):
                listed.append(queries)
                collections[module_name] = with_rule_labels(queries)
    return collections


def declared_route_rules() -> list[dict[str, Any]]:
    """Toutes les règles d'accès par route depuis la source unique access_control.rules."""
    return export_rules()
