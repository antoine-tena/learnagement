"""Tests de /rag/health sans vrai Qdrant (httpx.MockTransport)."""

import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

os.environ["INSTANCE_SECRET"] = "test-secret"

from typing import Never

import httpx
import jwt
import pytest
from app import app
from fastapi.testclient import TestClient
from rag import store as store_module
from rag.store import VectorStore


def token() -> dict[str, str]:
    payload = {
        "id": 1,
        "login": "prof@truc.com",
        "roles": ["connected_user"],
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    return {"Authorization": f"Bearer {jwt.encode(payload, 'test-secret', algorithm='HS256')}"}


def fake_store(handler: Callable[[httpx.Request], httpx.Response]) -> None:
    store_module._store = VectorStore(transport=httpx.MockTransport(handler))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_rag_health_ok(client: TestClient) -> None:
    fake_store(
        lambda r: httpx.Response(
            200, json={"result": {"collections": [{"name": "learnagement_docs"}]}}
        )
    )
    r = client.get("/rag/health", headers=token())
    assert r.json() == {
        "reachable": True,
        "collection": "learnagement_docs",
        "collection_exists": True,
    }


def test_rag_health_qdrant_down(client: TestClient) -> None:
    def down(request: httpx.Request) -> Never:
        raise httpx.ConnectError("refused")

    fake_store(down)
    assert client.get("/rag/health", headers=token()).json()["reachable"] is False


def test_rag_health_sans_jeton(client: TestClient) -> None:
    assert client.get("/rag/health").status_code == 401
