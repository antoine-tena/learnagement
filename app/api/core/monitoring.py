"""Suivi de production (GlitchTip / Sentry) sans fuite de données personnelles."""

from __future__ import annotations

import os
import re
from collections.abc import Callable

import sentry_sdk
from sentry_sdk.types import Event, Hint

REDACTED = "[filtered]"
EMAIL_REDACTED = "[email]"
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
# Le lien d'un agenda porte son jeton dans sa requête : elle disparaît de toute adresse.
_URL_QUERY_RE = re.compile(r"(\bhttps?://[^\s?\"'<>]+)\?[^\s\"'<>]*", re.IGNORECASE)
_SENSITIVE_KEYS = frozenset(
    {
        "authorization",
        "cookie",
        "cookies",
        "email",
        "http.query",
        "jwt",
        "login",
        "mail",
        "password",
        "passwd",
        "secret",
        "session",
        "set-cookie",
        "token",
        "access_token",
        "refresh_token",
        "username",
        "x-api-key",
        "x-internal-token",
    }
)
_SCRUBBED_FIELDS = (
    "message",
    "logentry",
    "exception",
    "breadcrumbs",
    "spans",
    "extra",
    "contexts",
    "tags",
)
DEFAULT_TRACES_RATE = 0.1


def _parse_traces_rate(raw: str | None) -> float:
    """Lit MONITORING_TRACES_RATE entre 0.0 et 1.0 (0.1 par défaut)."""
    if not raw or not raw.strip():
        return DEFAULT_TRACES_RATE
    try:
        rate = float(raw)
    except ValueError:
        return DEFAULT_TRACES_RATE
    return max(0.0, min(1.0, rate))


def _scrub_string(value: str) -> str:
    cleaned = _EMAIL_RE.sub(EMAIL_REDACTED, value)
    cleaned = _URL_QUERY_RE.sub(rf"\1?{REDACTED}", cleaned)
    return _BEARER_RE.sub(f"Bearer {REDACTED}", cleaned)


def _scrub_value(value: object, key: str | None = None) -> object:
    if key is not None and key.lower() in _SENSITIVE_KEYS:
        return REDACTED
    if isinstance(value, str):
        return _scrub_string(value)
    if isinstance(value, dict):
        return {str(k): _scrub_value(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_scrub_value(item) for item in value]
    return value


def _scrub_request(request: object, transaction: object = None) -> dict[str, object] | None:
    if not isinstance(request, dict):
        return None
    cleaned: dict[str, object] = dict(request)
    cleaned.pop("data", None)
    cleaned.pop("cookies", None)
    cleaned.pop("query_string", None)
    url = cleaned.get("url")
    if isinstance(transaction, str) and transaction.startswith("/"):
        cleaned["url"] = transaction
    elif isinstance(url, str):
        cleaned["url"] = _scrub_string(url.split("?", 1)[0])
    if isinstance(cleaned.get("headers"), dict):
        cleaned["headers"] = _scrub_value(cleaned["headers"])
    return cleaned


def _scrub_user(user: object) -> dict[str, object] | None:
    if not isinstance(user, dict):
        return None
    user_id = user.get("id")
    return {"id": user_id} if user_id is not None else None


def scrub_event(event: Event, _hint: Hint | None = None) -> Event:
    """Retire mails, logins, jetons, cookies et corps de requête ; garde user_id seul."""
    cleaned: dict[str, object] = dict(event)
    transaction = cleaned.get("transaction")
    if "request" in cleaned:
        req = _scrub_request(cleaned["request"], transaction=transaction)
        if req is None:
            cleaned.pop("request", None)
        else:
            cleaned["request"] = req
    if "user" in cleaned:
        user = _scrub_user(cleaned["user"])
        if user is None:
            cleaned.pop("user", None)
        else:
            cleaned["user"] = user
    for field in _SCRUBBED_FIELDS:
        if field in cleaned:
            cleaned[field] = _scrub_value(cleaned[field])
    return cleaned  # type: ignore[return-value]


def init_monitoring(
    dsn: str | None = None,
    traces_sample_rate: float | None = None,
    environment: str | None = None,
    extra_before_send: Callable[[Event, Hint], Event | None] | None = None,
) -> bool:
    """Initialise le SDK Sentry si MONITORING_DSN est défini ; sinon ne fait rien."""
    resolved_dsn = (os.getenv("MONITORING_DSN", "") if dsn is None else dsn).strip()
    if not resolved_dsn:
        return False
    rate = (
        _parse_traces_rate(os.getenv("MONITORING_TRACES_RATE"))
        if traces_sample_rate is None
        else traces_sample_rate
    )
    env = os.getenv("ENV", "dev") if environment is None else environment

    def before_send(event: Event, hint: Hint) -> Event | None:
        scrubbed = scrub_event(event, hint)
        if extra_before_send is not None:
            return extra_before_send(scrubbed, hint)
        return scrubbed

    def before_send_transaction(event: Event, hint: Hint) -> Event | None:
        return scrub_event(event, hint)

    sentry_sdk.init(
        dsn=resolved_dsn,
        send_default_pii=False,
        # Les variables d'une trace portent les valeurs reçues : des noms, des mails.
        include_local_variables=False,
        traces_sample_rate=rate,
        environment=env,
        before_send=before_send,
        before_send_transaction=before_send_transaction,
    )
    return True
