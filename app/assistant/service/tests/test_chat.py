"""Tests de /chat sans vrai LLM : le serveur LLM est simulé par httpx.MockTransport."""

import json
import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

os.environ["INSTANCE_SECRET"] = "test-secret"
os.environ["LLM_MODEL"] = "test-model"

from typing import Never

import httpx
import jwt
import pytest
from app import app
from fastapi.testclient import TestClient
from llm import client as llm_module
from llm.client import LLMClient


def make_token(secret: str = "test-secret", minutes: int = 5) -> str:
    payload = {
        "id": 1,
        "login": "prof@truc.com",
        "roles": ["connected_user", "enseignant"],
        "exp": datetime.now(UTC) + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def fake_llm(handler: Callable[[httpx.Request], httpx.Response]) -> None:
    llm_module._llm = LLMClient(transport=httpx.MockTransport(handler))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def ok_handler(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/models"):
        return httpx.Response(200, json={"data": [{"id": "test-model"}]})
    body = json.loads(request.content)
    assert body["model"] == "test-model"
    assert body["messages"][0]["role"] == "system"
    assert body["messages"][-1] == {"role": "user", "content": "Bonjour"}
    assert body["reasoning_effort"] == "none"
    return httpx.Response(200, json={"choices": [{"message": {"content": "Salut !"}}]})


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_ok(client: TestClient) -> None:
    fake_llm(ok_handler)
    r = client.post(
        "/chat", json={"message": "Bonjour"}, headers={"Authorization": f"Bearer {make_token()}"}
    )
    assert r.status_code == 200
    assert r.json() == {"answer": "Salut !", "model": "test-model"}


def test_chat_retire_balises_think(client: TestClient) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        content = "<think>je réfléchis...</think>\nSalut !"
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    fake_llm(handler)
    r = client.post(
        "/chat", json={"message": "Bonjour"}, headers={"Authorization": f"Bearer {make_token()}"}
    )
    assert r.json()["answer"] == "Salut !"


def test_chat_sans_jeton(client: TestClient) -> None:
    fake_llm(ok_handler)
    assert client.post("/chat", json={"message": "Bonjour"}).status_code == 401


def test_chat_jeton_mauvaise_signature(client: TestClient) -> None:
    fake_llm(ok_handler)
    r = client.post(
        "/chat",
        json={"message": "Bonjour"},
        headers={"Authorization": f"Bearer {make_token(secret='autre')}"},
    )
    assert r.status_code == 401


def test_chat_jeton_expire(client: TestClient) -> None:
    fake_llm(ok_handler)
    r = client.post(
        "/chat",
        json={"message": "Bonjour"},
        headers={"Authorization": f"Bearer {make_token(minutes=-1)}"},
    )
    assert r.status_code == 401


def test_chat_llm_indisponible(client: TestClient) -> None:
    def down(request: httpx.Request) -> Never:
        raise httpx.ConnectError("refused")

    fake_llm(down)
    r = client.post(
        "/chat", json={"message": "Bonjour"}, headers={"Authorization": f"Bearer {make_token()}"}
    )
    assert r.status_code == 503


def test_llm_health(client: TestClient) -> None:
    fake_llm(ok_handler)
    r = client.get("/llm/health", headers={"Authorization": f"Bearer {make_token()}"})
    assert r.json()["model_available"] is True
