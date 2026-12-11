"""Point d'entrée unique des règles d'accès et de leur évaluation/export."""

from access_control.evaluator import evaluate_rule
from access_control.exporter import (
    ROUTE_RULES,
    export_rules,
    export_rules_json,
    get_route_rule,
    serialize_rule,
)

__all__ = [
    "ROUTE_RULES",
    "evaluate_rule",
    "export_rules",
    "export_rules_json",
    "get_route_rule",
    "serialize_rule",
]
