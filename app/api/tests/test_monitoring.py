"""Tests du suivi de production (GlitchTip / Sentry) et du filtrage des données personnelles."""

from __future__ import annotations

import pytest
import sentry_sdk
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sentry_sdk.types import Event, Hint

from app import app as api_app
from core.monitoring import EMAIL_REDACTED, REDACTED, init_monitoring, scrub_event


@pytest.fixture(autouse=True)
def _reset_sentry() -> None:
    sentry_sdk.init(dsn=None)


def test_empty_dsn_is_a_noop_and_health_routes_respond(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MONITORING_DSN", "")
    assert init_monitoring() is False
    client = TestClient(api_app)
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/api/health").json() == {"status": "ok"}


def test_error_message_scrubs_email_before_sending() -> None:
    event: Event = {
        "message": "Échec pour alice@example.org avec Bearer secret-jwt-token",
        "exception": {
            "values": [{"type": "RuntimeError", "value": "Utilisateur alice@example.org bloqué"}]
        },
        "user": {"id": 42, "email": "alice@example.org", "username": "alice"},
        "extra": {"login": "alice", "token": "tok-123"},
        "request": {
            "method": "POST",
            "url": "https://learn.example.org/etudiants/42?token=abc",
            "data": {"password": "secret"},
            "cookies": {"session": "xyz"},
            "headers": {"authorization": "Bearer abc", "cookie": "s=1", "x-ok": "1"},
        },
    }
    cleaned = scrub_event(event)
    serialized = str(cleaned)
    assert "alice@example.org" not in serialized
    assert EMAIL_REDACTED in str(cleaned["message"])
    assert cleaned["user"] == {"id": 42}
    assert cleaned["extra"] == {"login": REDACTED, "token": REDACTED}
    req = cleaned["request"]
    assert "data" not in req
    assert "cookies" not in req
    assert req["headers"] == {"authorization": REDACTED, "cookie": REDACTED, "x-ok": "1"}


def test_exception_in_parameterized_route_captures_template_without_pii() -> None:
    captured: list[Event] = []

    def capture(event: Event, _hint: Hint) -> None:
        captured.append(event)
        return None

    assert init_monitoring(
        dsn="http://public@glitchtip.invalid/1",
        traces_sample_rate=1.0,
        environment="test",
        extra_before_send=capture,
    )

    test_app = FastAPI()

    @test_app.get("/etudiants/{id_etudiant}")
    def read_student(id_etudiant: int) -> dict[str, int]:
        sentry_sdk.set_user({"id": id_etudiant, "email": "alice@example.org", "username": "alice"})
        raise RuntimeError("Erreur pour alice@example.org (login=alice)")

    client = TestClient(test_app, raise_server_exceptions=False)
    response = client.get("/etudiants/99", headers={"Authorization": "Bearer topsecret"})
    assert response.status_code == 500
    assert len(captured) == 1
    event = captured[0]
    assert event["transaction"] == "/etudiants/{id_etudiant}"
    assert event["user"] == {"id": 99}
    serialized = str(event)
    assert "alice@example.org" not in serialized
    assert "topsecret" not in serialized


def test_local_variables_never_leave_with_an_error() -> None:
    """Les variables d'une trace portent ce que la route a reçu : des noms, par exemple."""
    captured: list[Event] = []

    def capture(event: Event, _hint: Hint) -> None:
        captured.append(event)
        return None

    assert init_monitoring(
        dsn="http://public@glitchtip.invalid/1", environment="test", extra_before_send=capture
    )

    teacher_line = "".join(["FICTIF ", "CAMILLE"])  # absent du code source de la trace
    try:
        raise RuntimeError("import interrompu")
    except RuntimeError:
        sentry_sdk.capture_exception()

    assert len(captured) == 1
    assert teacher_line not in str(captured[0])
