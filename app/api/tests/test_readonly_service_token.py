"""Tests du jeton de service en lecture seule (learnagement#T-42)."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import api.dependencies as api_deps
from access_control.checker import check_access
from app import app
from auth.service_token import READONLY_SERVICE_ALLOWED_ROUTES, make_readonly_service_user
from models.request import SQLRequest

SERVICE_TOKEN = "test-readonly-service-token-32-chars"
OK = 200
UNAUTHORIZED = 401
FORBIDDEN = 403


class _FakeResult:
    returns_rows = True

    def mappings(self) -> list[dict[str, Any]]:
        return [{"ok": 1}]


class _FakeConnection:
    def execute(self, statement: object, params: dict[str, Any]) -> _FakeResult:
        return _FakeResult()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("READONLY_SERVICE_TOKEN", SERVICE_TOKEN)

    @contextmanager
    def fake_get_connection() -> Iterator[_FakeConnection]:
        yield _FakeConnection()

    monkeypatch.setattr(api_deps, "get_connection", fake_get_connection)
    return TestClient(app)


def _auth_headers(token: str = SERVICE_TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    "url",
    [
        "/m2c3?id_filiere=1&id_statut=1",
        "/modules/responsables",
        "/modules/responsables/1",
        "/modules/etudiants/1",
        "/disciplines",
        "/module/1/apc",
        "/filieres/IDU/maquette",
        "/modules/intervenants",
        "/modules/intervenants/1",
        "/modules/sequencages/1",
        "/modules/sequences/1",
        "/modules/sessions/1",
        "/modules/1/dependencies",
        "/modules/1/sequence_dependencies",
        "/modules/gantt/1",
        "/modules/gantt/etudiant/1",
    ],
)
def test_allowed_maquette_and_module_get_routes_return_200(client: TestClient, url: str) -> None:
    response = client.get(url, headers=_auth_headers())
    assert response.status_code == OK
    assert response.json() == [{"ok": 1}]


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("POST", "/modules"),
        ("PATCH", "/module/1"),
        ("POST", "/modules/1/sequencage"),
        ("PATCH", "/modules/1/sequencages/1"),
        ("DELETE", "/modules/1/sequencages/1"),
        ("POST", "/modules/1/dependencies"),
        ("DELETE", "/modules/1/dependencies/1/2"),
        ("PATCH", "/modules/1/sequences/1"),
        ("PATCH", "/modules/1/sessions/1"),
    ],
)
def test_write_methods_on_modules_return_403(client: TestClient, method: str, url: str) -> None:
    response = client.request(method, url, headers=_auth_headers(), json={})
    assert response.status_code == FORBIDDEN


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("GET", "/etudiants"),
        ("GET", "/etudiants/1"),
        ("GET", "/enseignants"),
        ("GET", "/enseignants/1/stages"),
        ("GET", "/university/admin/catalog"),
        ("GET", "/access_auth"),
        ("POST", "/admin/etudiants/"),
    ],
)
def test_other_domains_return_403(client: TestClient, method: str, url: str) -> None:
    response = client.request(method, url, headers=_auth_headers())
    assert response.status_code == FORBIDDEN


def test_missing_or_invalid_token_returns_401(client: TestClient) -> None:
    assert client.get("/m2c3?id_filiere=1&id_statut=1").status_code == UNAUTHORIZED
    assert (
        client.get(
            "/m2c3?id_filiere=1&id_statut=1", headers=_auth_headers("wrong-token")
        ).status_code
        == UNAUTHORIZED
    )


def test_unconfigured_service_token_returns_401(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("READONLY_SERVICE_TOKEN", raising=False)
    response = client.get("/m2c3?id_filiere=1&id_statut=1", headers=_auth_headers())
    assert response.status_code == UNAUTHORIZED


def test_check_access_rejects_write_sql_for_service_user() -> None:
    service_user = make_readonly_service_user()
    write_req = SQLRequest(
        request="DELETE FROM MAQUETTE_module WHERE id_module = 1",
        allowedRolesRequester=["connected_user"],
    )
    with pytest.raises(HTTPException) as exc:
        check_access(write_req, service_user)
    assert exc.value.status_code == FORBIDDEN

    read_req = SQLRequest(
        request="SELECT 1",
        allowedRolesRequester={"roles": ["responsable_etudes"]},
    )
    check_access(read_req, service_user)


def test_openapi_documents_service_token_and_allowed_routes() -> None:
    schema = app.openapi()
    schemes = schema["components"]["securitySchemes"]
    assert "ServiceTokenBearer" in schemes
    assert schemes["ServiceTokenBearer"]["scheme"] == "bearer"

    paths = schema["paths"]
    for route_path in READONLY_SERVICE_ALLOWED_ROUTES:
        get_op = paths[route_path]["get"]
        assert {"ServiceTokenBearer": []} in get_op["security"]
        assert get_op["x-readonly-service-token"] is True
