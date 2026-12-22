"""Matrice route x profil : vérifie les droits d'accès des routes sur une base SQLite."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Connection
from sqlalchemy.pool import StaticPool

from access_control.rules import ROUTE_RULES, evaluate_rule
from api.dependencies import get_current_active_user
from app import app
from models.user import User
from tests.access_matrix_fixtures import (
    FAKE_DATA_SCHEMA,
    PATH_PARAMS,
    PROFILES,
    ROUTE_PAYLOADS,
    ROUTE_QUERY_PARAMS,
    RULE_PARAMS,
)
from tests.access_matrix_grades import GRADES_PAYLOADS, GRADES_SCHEMA

# Routes système historiques qui renvoient 200 avec un corps d'erreur au lieu de 403.
LEGACY_200_ON_DENY = frozenset(
    {
        ("GET", "/access_auth"),
        ("GET", "/access_auth_tree"),
        ("GET", "/access_auth_tree_sqlglot"),
    }
)

# Route Traefik forwardAuth : anonyme côté JWT API, renvoie 401 sans session projet.
TRAEFIK_FORWARD_AUTH = frozenset({("GET", "/projects/auth")})


def _instantiate_path(path: str) -> str:
    resolved = path
    for placeholder, value in PATH_PARAMS.items():
        resolved = resolved.replace(placeholder, value)
    return resolved


def _expected_allowed(method: str, path: str, user: User | None) -> bool:
    rule = ROUTE_RULES[(method, path)]
    params = dict(RULE_PARAMS)
    if user is not None and path.startswith("/user/{id}"):
        # Pour /user/{id}/calendars, le chemin utilise id=101 (seul l'étudiant 101 en est owner).
        params["user_id"] = 101
    return evaluate_rule(rule, user, params)


@pytest.fixture(scope="module")
def matrix_client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _register_mysql_shims(dbapi_conn: sqlite3.Connection, _record: object) -> None:
        dbapi_conn.create_function("CURDATE", 0, lambda: "2026-12-10")
        dbapi_conn.create_function("NOW", 0, lambda: "2026-12-10 12:00:00")
        dbapi_conn.create_function("DATE_FORMAT", 2, lambda d, _fmt: str(d) if d else None)
        dbapi_conn.create_function("CONCAT", -1, lambda *args: "".join(str(a or "") for a in args))

    raw = engine.raw_connection()
    try:
        raw.executescript(FAKE_DATA_SCHEMA + GRADES_SCHEMA)
        raw.commit()
    finally:
        raw.close()

    @contextmanager
    def _sqlite_connection() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    import api.dependencies as api_deps
    import db.connection as db_conn

    orig_api_get_conn = api_deps.get_connection
    orig_db_get_conn = db_conn.get_connection
    orig_db_engine = db_conn._engine
    api_deps.get_connection = _sqlite_connection
    db_conn.get_connection = _sqlite_connection
    db_conn._engine = engine

    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        api_deps.get_connection = orig_api_get_conn
        db_conn.get_connection = orig_db_get_conn
        db_conn._engine = orig_db_engine
        app.dependency_overrides.clear()
        engine.dispose()


def _route_id(key: object) -> str:
    return f"{key[0]} {key[1]}" if isinstance(key, tuple) else str(key)


def _route_sort_key(key: tuple[str, str]) -> tuple[str, str]:
    return (key[1], key[0])


SORTED_ROUTES: list[tuple[str, str]] = sorted(ROUTE_RULES, key=_route_sort_key)


@pytest.mark.parametrize("profile_name", list(PROFILES.keys()))
@pytest.mark.parametrize(
    ("method", "path"),
    SORTED_ROUTES,
    ids=_route_id,
)
def test_route_profile_access_matrix(
    matrix_client: TestClient,
    method: str,
    path: str,
    profile_name: str,
) -> None:
    user = PROFILES[profile_name]
    if user is None:
        app.dependency_overrides.pop(get_current_active_user, None)
    else:
        app.dependency_overrides[get_current_active_user] = lambda u=user: u

    url = _instantiate_path(path).replace("{id_learning_unit}", "1")
    kwargs: dict[str, Any] = {}
    if (method, path) in ROUTE_QUERY_PARAMS:
        kwargs["params"] = ROUTE_QUERY_PARAMS[(method, path)]
    if method in ("POST", "PUT", "PATCH"):
        kwargs["json"] = (ROUTE_PAYLOADS | GRADES_PAYLOADS).get((method, path), {})

    response = matrix_client.request(method, url, **kwargs)
    is_allowed = _expected_allowed(method, path, user)

    if user is None and ROUTE_RULES[(method, path)] != "anonymous":
        assert response.status_code == 401, (
            f"{method} {path} ({profile_name}) devrait renvoyer 401, reçu {response.status_code}"
        )
    elif not is_allowed:
        if (method, path) in LEGACY_200_ON_DENY:
            assert response.status_code == 200
        else:
            assert response.status_code == 403, (
                f"{method} {path} ({profile_name}) devrait renvoyer 403, "
                f"reçu {response.status_code}"
            )
    else:
        if (method, path) in TRAEFIK_FORWARD_AUTH:
            assert response.status_code in (200, 401)
            return
        assert response.status_code not in (401, 403), (
            f"{method} {path} ({profile_name}) devrait être autorisé, reçu {response.status_code}"
        )
