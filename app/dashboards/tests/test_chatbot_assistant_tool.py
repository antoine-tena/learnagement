"""Tests de l'outil chatbot appelant le service d'assistant documentaire."""

from typing import Any

import pytest
import requests

from apc_dash.apc20_chatbot_tools import GEMINI_TOOLS, execute_tool
from apc_dash.apc20_chatbot_tools.assistant_client import rechercher_documents_formation


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 400

    def json(self) -> dict[str, Any]:
        return self._payload


def test_tool_schema_is_registered() -> None:
    names = {tool["name"] for tool in GEMINI_TOOLS}
    assert "rechercher_documents_formation" in names


def test_graceful_fallback_when_assistant_url_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ASSISTANT_URL", raising=False)
    result = rechercher_documents_formation("débouchés IDU")
    assert "pas configuré" in result


def test_queries_assistant_service_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSISTANT_URL", "http://assistant:8060/")
    captured: dict[str, Any] = {}

    def fake_post(url: str, json: dict[str, Any], timeout: float) -> _FakeResponse:
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return _FakeResponse(200, {"status": "ok", "answer": "Réponse basée sur les documents."})

    monkeypatch.setattr(requests, "post", fake_post)
    result = execute_tool(
        "rechercher_documents_formation",
        {"query": "débouchés", "formation": "idu", "category": "metiers"},
        token="unused",
    )
    assert result == "Réponse basée sur les documents."
    assert captured["url"] == "http://assistant:8060/query"
    assert captured["json"] == {"query": "débouchés", "formation": "idu", "category": "metiers"}


@pytest.mark.parametrize(
    ("status_code", "payload", "expected_fragment"),
    [
        (
            503,
            {"status": "unindexed", "answer": "Index documentaire non construit."},
            "non construit",
        ),
        (429, {"error": "full"}, "saturé"),
        (400, {"error": "Requête vide"}, "Requête vide"),
        (500, {}, "HTTP 500"),
    ],
)
def test_handles_http_error_statuses_gracefully(
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
    payload: dict[str, Any],
    expected_fragment: str,
) -> None:
    monkeypatch.setenv("ASSISTANT_URL", "http://assistant:8060")
    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: _FakeResponse(status_code, payload),
    )
    result = rechercher_documents_formation("débouchés")
    assert expected_fragment in result


def test_handles_connection_error_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSISTANT_URL", "http://assistant:8060")

    def raise_conn_error(*args: object, **kwargs: object) -> None:
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "post", raise_conn_error)
    result = rechercher_documents_formation("débouchés")
    assert "temporairement indisponible" in result
