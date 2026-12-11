"""Tests de l'instrumentation OpenTelemetry optionnelle (`core.telemetry`)."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.telemetry import init_telemetry, parse_otlp_endpoint


def test_parse_otlp_endpoint_handles_empty_and_trailing_slash() -> None:
    assert parse_otlp_endpoint(None) is None
    assert parse_otlp_endpoint("") is None
    assert parse_otlp_endpoint("   ") is None
    assert parse_otlp_endpoint("http://otel:4318/") == "http://otel:4318"


def test_telemetry_disabled_when_endpoint_unset_or_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    app = FastAPI()
    assert init_telemetry(app) is False

    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "  ")
    assert init_telemetry(app) is False


def test_telemetry_emits_trace_and_metric_without_pii() -> None:
    exported: list[tuple[str, dict[str, Any]]] = []
    app = FastAPI()

    @app.get("/etudiants/{student_id}")
    def get_student(student_id: int) -> dict[str, int]:
        return {"id": student_id}

    assert init_telemetry(
        app,
        endpoint="http://collector.invalid:4318/",
        service_name="learnagement-api-test",
        exporter=lambda path, payload: exported.append((path, payload)),
    )

    client = TestClient(app)
    response = client.get(
        "/etudiants/42?token=secret-query",
        headers={"Authorization": "Bearer secret-jwt"},
    )
    assert response.status_code == 200
    assert [path for path, _ in exported] == ["/v1/traces", "/v1/metrics"]

    trace_payload = exported[0][1]
    span = trace_payload["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    assert span["name"] == "GET /etudiants/{student_id}"
    attrs = {item["key"]: item["value"] for item in span["attributes"]}
    assert attrs["http.route"] == {"stringValue": "/etudiants/{student_id}"}
    assert attrs["http.response.status_code"] == {"intValue": 200}

    serialized = str(exported)
    assert "secret-query" not in serialized
    assert "secret-jwt" not in serialized


def test_telemetry_exporter_failure_does_not_break_requests() -> None:
    app = FastAPI()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    def broken_exporter(_path: str, _payload: dict[str, Any]) -> None:
        raise RuntimeError("collector unreachable")

    assert init_telemetry(
        app,
        endpoint="http://collector.invalid:4318",
        exporter=broken_exporter,
    )

    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
