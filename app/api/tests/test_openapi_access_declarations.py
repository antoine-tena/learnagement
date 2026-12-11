"""Vérifie que chaque route d'openapi.json déclare ses droits dans access_control.rules."""

import json
from pathlib import Path

from access_control.rules import ROUTE_RULES, export_rules, export_rules_json
from app import app
from system.access_auth.catalog import declared_route_rules

OPENAPI_PATH = Path(__file__).resolve().parent.parent / "openapi.json"
HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete"})
# Routes qui déclarent oauth2_scheme_optional dans OpenAPI tout en acceptant les appels anonymes.
OPTIONAL_AUTH_ANONYMOUS = frozenset({("POST", "/logout")})


def _openapi_operations(schema: dict[str, object]) -> dict[tuple[str, str], dict[str, object]]:
    paths = schema["paths"]
    assert isinstance(paths, dict)
    operations: dict[tuple[str, str], dict[str, object]] = {}
    for path, methods in paths.items():
        assert isinstance(methods, dict)
        for method, operation in methods.items():
            if method in HTTP_METHODS:
                assert isinstance(operation, dict)
                operations[(method.upper(), path)] = operation
    return operations


def test_every_openapi_route_declares_access_rule() -> None:
    schema = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
    openapi_ops = _openapi_operations(schema)

    missing = sorted(set(openapi_ops) - set(ROUTE_RULES))
    stale = sorted(set(ROUTE_RULES) - set(openapi_ops))

    assert missing == [], f"Routes sans déclaration dans access_control.rules : {missing}"
    assert stale == [], f"Règles obsolètes absentes d'openapi.json : {stale}"


def test_live_app_matches_openapi_declarations() -> None:
    live_ops = _openapi_operations(app.openapi())
    missing = sorted(set(live_ops) - set(ROUTE_RULES))
    assert missing == [], f"Routes de l'app absentes de ROUTE_RULES : {missing}"


def test_openapi_security_matches_anonymous_declarations() -> None:
    schema = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
    openapi_ops = _openapi_operations(schema)

    for key, operation in openapi_ops.items():
        rule = ROUTE_RULES[key]
        has_security = "security" in operation
        if rule == "anonymous":
            if key not in OPTIONAL_AUTH_ANONYMOUS:
                assert not has_security, (
                    f"{key} est déclarée anonymous mais exige un jeton dans OpenAPI"
                )
        else:
            assert has_security, f"{key} n'est pas anonymous mais n'a pas de sécurité dans OpenAPI"


def test_rules_export_to_json() -> None:
    exported = export_rules()
    raw_json = export_rules_json()
    parsed = json.loads(raw_json)

    assert len(exported) == len(ROUTE_RULES)
    assert parsed == exported
    assert declared_route_rules() == exported
    for entry in parsed:
        assert set(entry.keys()) == {"method", "path", "auth_required", "rule"}
        assert isinstance(entry["auth_required"], bool)
