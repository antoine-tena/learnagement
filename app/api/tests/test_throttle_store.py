"""La table des compteurs des limites, et ce qui se passe quand elle ne répond pas."""

import time
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

from app import app
from auth import authenticate_lnm, login_throttle
from auth.rate_limit import ACTIVATION_RATE_LIMIT, limiter
from repositories import throttle_counters
from repositories.rate_limit_storage import DatabaseRateLimitStorage
from tests import throttle_database

UNAUTHORIZED = 401
TOO_MANY_REQUESTS = 429
LOGIN = "alice.fictive@example.org"
IP = "testclient"  # le pair que voit la route sous `TestClient`
MIGRATION = (
    Path(__file__).resolve().parents[3]
    / "database/migrations-postgres/V0.5.12__throttle_counter.sql"
)


@pytest.fixture(autouse=True)
def clean_memory() -> Iterator[None]:
    """Vide ce qu'un processus garde en mémoire, dont l'état de panne de `slowapi`."""
    login_throttle.clear()
    yield
    login_throttle.clear()
    limiter._storage_dead = False
    limiter._fallback_storage.reset()


def break_store(monkeypatch: pytest.MonkeyPatch) -> None:
    def unreachable() -> None:
        raise OperationalError("SELECT", {}, ConnectionError("base injoignable"))

    monkeypatch.setattr(throttle_counters, "get_connection", unreachable)
    monkeypatch.setattr(throttle_counters, "get_read_connection", unreachable)


def fail(times: int) -> None:
    for _ in range(times):
        login_throttle.check(LOGIN, IP)
        login_throttle.register_failure(LOGIN, IP)


def stored_rows(engine: Engine) -> list[tuple[str, int]]:
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT counter_key, hits FROM LNM_throttle_counter"))
        return [(row.counter_key, row.hits) for row in rows]


def post_login() -> int:
    form = {"username": LOGIN, "password": "faux"}
    with patch.object(authenticate_lnm, "get_user", return_value=None):
        return int(TestClient(app).post("/token", data=form).status_code)


def test_a_process_starting_afresh_sees_the_lock_in_the_table() -> None:
    fail(login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    login_throttle.clear()  # la mémoire d'un processus neuf
    assert post_login() == TOO_MANY_REQUESTS


def test_the_table_holds_no_login_or_address(throttle_engine: Engine) -> None:
    post_login()
    written = str(stored_rows(throttle_engine))
    for personal in (LOGIN, "alice", IP):
        assert personal not in written
    assert written.count("rate:") == 1
    assert written.count("account_ip:") == 1


def test_an_expired_counter_starts_again_from_zero() -> None:
    assert throttle_counters.add_hits("ip:abc", now=1000.0, ttl_seconds=10) == 1
    assert throttle_counters.add_hits("ip:abc", now=1005.0, ttl_seconds=10) == 2
    assert throttle_counters.add_hits("ip:abc", now=1011.0, ttl_seconds=10) == 1


def test_only_a_renewing_counter_pushes_its_expiry_back() -> None:
    throttle_counters.add_hits("fixed", now=1000.0, ttl_seconds=10)
    throttle_counters.add_hits("fixed", now=1008.0, ttl_seconds=10)
    throttle_counters.add_hits("renewed", now=1000.0, ttl_seconds=10, renews_expiry=True)
    throttle_counters.add_hits("renewed", now=1008.0, ttl_seconds=10, renews_expiry=True)
    assert throttle_counters.read_window("fixed", 1009.0) == (2, 1010.0)
    assert throttle_counters.read_window("renewed", 1009.0) == (2, 1018.0)


def test_expired_rows_are_purged(throttle_engine: Engine) -> None:
    throttle_counters.add_hits("ip:old", now=1000.0, ttl_seconds=10)
    login_throttle.check(LOGIN, IP)
    assert stored_rows(throttle_engine) == []


def test_the_account_alert_is_raised_once_across_addresses() -> None:
    with structlog.testing.capture_logs() as events:
        for number in range(login_throttle.ACCOUNT_ALERT_FAILURES + 5):
            login_throttle.register_failure(LOGIN, f"198.51.100.{number}")
            login_throttle.clear()  # chaque échec arrive dans un autre processus
    alerts = [event for event in events if event["event"] == "auth.account_failures_alert"]
    assert len(alerts) == 1


def test_without_the_table_the_login_is_still_limited(monkeypatch: pytest.MonkeyPatch) -> None:
    break_store(monkeypatch)
    free_attempts = login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP
    statuses = [post_login() for _ in range(free_attempts + 1)]
    assert statuses == [UNAUTHORIZED] * free_attempts + [TOO_MANY_REQUESTS]


def test_the_store_failure_is_logged_without_personal_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    break_store(monkeypatch)
    with structlog.testing.capture_logs() as events:
        login_throttle.register_failure(LOGIN, IP)
        login_throttle.reset(LOGIN, IP)
    failures = [event for event in events if event["event"] == "auth.throttle_store_unavailable"]
    assert {event["error_type"] for event in failures} == {"OperationalError"}
    assert LOGIN not in str(events)
    assert IP not in str(events)


def test_a_lock_taken_during_an_outage_outlives_it() -> None:
    with pytest.MonkeyPatch.context() as outage:
        break_store(outage)
        fail(login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    assert post_login() == TOO_MANY_REQUESTS


def test_without_the_table_the_route_limit_counts_in_memory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    break_store(monkeypatch)
    threshold = int(ACTIVATION_RATE_LIMIT.split("/")[0])
    confirm = {"token": "inconnu", "password": "un-mot-de-passe-solide"}
    with (
        patch("domains.account_activation.routes.get_connection"),
        patch("domains.account_activation.routes.service.activate", return_value=False),
    ):
        client = TestClient(app)
        statuses = [
            client.post("/account-activation/confirm", json=confirm).status_code
            for _ in range(threshold + 1)
        ]
    assert TOO_MANY_REQUESTS not in statuses[:-1]
    assert statuses[-1] == TOO_MANY_REQUESTS


def test_the_rate_storage_reports_whether_the_table_answers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    storage = DatabaseRateLimitStorage()
    assert storage.check()
    storage.incr("cle", 60)
    assert storage.get("cle") == 1
    assert storage.get_expiry("cle") > time.time()
    storage.clear("cle")
    assert storage.get("cle") == 0
    break_store(monkeypatch)
    assert not storage.check()


def test_the_migration_creates_the_table_the_counters_use(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if not MIGRATION.exists():
        pytest.skip("Le conteneur de développement ne monte que app/api")
    engine = throttle_database.engine_for(throttle_database.IN_MEMORY_URL)
    statements = [part for part in MIGRATION.read_text().split(";\n") if part.strip()]
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))
    throttle_database.use_engine(monkeypatch, engine)
    assert throttle_counters.add_hits("ip:abc", now=1.0, ttl_seconds=1, lock_seconds=float) == 1
    assert throttle_counters.locked_until(["ip:abc"], 1.0) == 2.0
