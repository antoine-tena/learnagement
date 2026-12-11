"""Tests du suivi de production Dash (GlitchTip / Sentry)."""

import pytest
import sentry_sdk

from core.monitoring import EMAIL_REDACTED, REDACTED, init_monitoring, scrub_event


@pytest.fixture(autouse=True)
def _reset_sentry():
    sentry_sdk.init(dsn=None)


def test_empty_dsn_is_a_noop(monkeypatch):
    monkeypatch.setenv("MONITORING_DSN", "")
    assert init_monitoring() is False


def test_scrub_event_removes_emails_tokens_and_keeps_user_id():
    cleaned = scrub_event(
        {
            "message": "Erreur pour alice@example.org",
            "user": {"id": 7, "email": "alice@example.org", "username": "alice"},
            "extra": {"login": "alice", "token": "secret"},
            "request": {
                "url": "/dash/stages?token=123",
                "data": {"body": "secret"},
                "cookies": {"session": "abc"},
                "headers": {"cookie": "s=1", "x-trace": "ok"},
            },
        }
    )
    assert "alice@example.org" not in str(cleaned)
    assert EMAIL_REDACTED in cleaned["message"]
    assert cleaned["user"] == {"id": 7}
    assert cleaned["extra"] == {"login": REDACTED, "token": REDACTED}
    assert "data" not in cleaned["request"]
    assert "cookies" not in cleaned["request"]
    assert cleaned["request"]["headers"] == {"cookie": REDACTED, "x-trace": "ok"}


def test_init_monitoring_captures_scrubbed_event():
    captured = []

    def capture(event, _hint):
        captured.append(event)
        return None

    assert init_monitoring(
        dsn="http://public@glitchtip.invalid/1",
        traces_sample_rate=0.1,
        environment="test",
        extra_before_send=capture,
    )
    sentry_sdk.set_user({"id": 12, "email": "alice@example.org"})
    sentry_sdk.capture_exception(RuntimeError("boom alice@example.org"))
    assert len(captured) == 1
    assert captured[0]["user"] == {"id": 12}
    assert "alice@example.org" not in str(captured[0])
