import json

from access_control.route_rules_core import ROUTE_RULES_CORE
from access_control.route_rules_domains import ROUTE_RULES_DOMAINS
from access_control.types import AccessRule

ROUTE_RULES: dict[tuple[str, str], AccessRule] = ROUTE_RULES_CORE | ROUTE_RULES_DOMAINS


def get_route_rule(method: str, path: str) -> AccessRule:
    """Retourne la règle d'accès déclarée pour une route (méthode, chemin OpenAPI)."""
    key = (method.upper(), path)
    if key not in ROUTE_RULES:
        raise KeyError(f"Aucune règle d'accès déclarée pour {method.upper()} {path}")
    return ROUTE_RULES[key]


def serialize_rule(rule: AccessRule) -> str | list[str] | dict[str, object]:
    """Convertit une règle d'accès en données pures sérialisables en JSON."""
    if isinstance(rule, str):
        return rule
    if isinstance(rule, list):
        return list(rule)
    if isinstance(rule, dict):
        serialized: dict[str, object] = {}
        for key, value in rule.items():
            if key == "predicate" and callable(value):
                serialized[key] = getattr(value, "__name__", str(value))
            else:
                serialized[key] = value
        return serialized
    if callable(rule):
        return {"callable": getattr(rule, "__name__", str(rule))}
    raise ValueError(f"Type de règle non supporté pour l'export JSON : {type(rule)}")


def export_rules() -> list[dict[str, object]]:
    """Exporte les règles d'accès des routes en données pures (triées par chemin, méthode)."""
    return [
        {
            "method": method,
            "path": path,
            "auth_required": rule != "anonymous",
            "rule": serialize_rule(rule),
        }
        for (method, path), rule in sorted(
            ROUTE_RULES.items(), key=lambda item: (item[0][1], item[0][0])
        )
    ]


def export_rules_json(*, indent: int = 2) -> str:
    """Exporte toutes les règles d'accès des routes en chaîne JSON."""
    return json.dumps(export_rules(), indent=indent, ensure_ascii=False)
