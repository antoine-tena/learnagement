from collections.abc import Iterator
from unittest.mock import patch

import pytest
import structlog
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import app
from auth import authenticate_lnm, login_throttle
from auth.rate_limit import limiter
from core.counter_keys import counter_key
from models.user import UserInDB
from repositories import throttle_counters

TOO_MANY_REQUESTS = 429
UNAUTHORIZED = 401
FICTIONAL_LOGIN = "alice.fictive@example.org"
FICTIONAL_PASSWORD = "mot-de-passe-fictif"
CLIENT_IP = "203.0.113.7"
OTHER_IP = "203.0.113.8"


@pytest.fixture(autouse=True)
def clean_counters() -> Iterator[None]:
    login_throttle.clear()
    limiter.reset()
    yield
    login_throttle.clear()
    limiter.reset()


@pytest.fixture
def clock() -> Iterator[list[float]]:
    """Une horloge que le test avance."""
    now = [1000.0]
    with patch.object(login_throttle, "_now", lambda: now[0]):
        yield now


def fail(login: str, ip: str, times: int) -> None:
    for _ in range(times):
        login_throttle.check(login, ip)
        login_throttle.register_failure(login, ip)


def is_locked(login: str, ip: str) -> bool:
    try:
        login_throttle.check(login, ip)
    except HTTPException as error:
        assert error.status_code == TOO_MANY_REQUESTS
        return True
    return False


def failures_of_address(ip: str) -> int:
    return throttle_counters.read_window(counter_key("ip", ip), login_throttle._now())[0]


def test_five_failures_are_free_then_the_pair_is_locked(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN, CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP - 1)
    assert not is_locked(FICTIONAL_LOGIN, CLIENT_IP)
    login_throttle.register_failure(FICTIONAL_LOGIN, CLIENT_IP)
    assert is_locked(FICTIONAL_LOGIN, CLIENT_IP)


def test_the_lock_answers_with_a_retry_after_that_grows(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN, CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    with pytest.raises(HTTPException) as first:
        login_throttle.check(FICTIONAL_LOGIN, CLIENT_IP)
    assert first.value.headers == {"Retry-After": str(login_throttle.BASE_DELAY_SECONDS + 1)}
    clock[0] += login_throttle.BASE_DELAY_SECONDS + 1
    login_throttle.register_failure(FICTIONAL_LOGIN, CLIENT_IP)
    with pytest.raises(HTTPException) as second:
        login_throttle.check(FICTIONAL_LOGIN, CLIENT_IP)
    assert second.value.headers == {"Retry-After": str(login_throttle.BASE_DELAY_SECONDS * 2 + 1)}


def test_the_lock_ends_after_its_delay(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN, CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    clock[0] += login_throttle.BASE_DELAY_SECONDS + 1
    assert not is_locked(FICTIONAL_LOGIN, CLIENT_IP)


def test_the_delay_never_exceeds_its_ceiling(clock: list[float]) -> None:
    for _ in range(40):
        login_throttle.register_failure(FICTIONAL_LOGIN, CLIENT_IP)
    with pytest.raises(HTTPException) as locked:
        login_throttle.check(FICTIONAL_LOGIN, CLIENT_IP)
    assert locked.value.headers == {"Retry-After": str(login_throttle.MAX_DELAY_SECONDS + 1)}


def test_failures_are_forgotten_after_the_window(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN, CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    clock[0] += login_throttle.WINDOW_SECONDS + 1
    assert not is_locked(FICTIONAL_LOGIN, CLIENT_IP)
    login_throttle.register_failure(FICTIONAL_LOGIN, CLIENT_IP)
    assert not is_locked(FICTIONAL_LOGIN, CLIENT_IP)


def test_the_account_is_compared_without_case_or_spaces(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN.upper(), CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    assert is_locked(f"  {FICTIONAL_LOGIN} ", CLIENT_IP)


def test_another_address_keeps_its_own_counter_for_the_same_account(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN, CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
    assert not is_locked(FICTIONAL_LOGIN, OTHER_IP)


def test_one_address_failing_on_many_accounts_is_locked_later(clock: list[float]) -> None:
    for number in range(login_throttle.FREE_ATTEMPTS_PER_IP - 1):
        login_throttle.register_failure(f"compte-{number}", CLIENT_IP)
    assert not is_locked("compte-nouveau", CLIENT_IP)
    login_throttle.register_failure("compte-dernier", CLIENT_IP)
    assert is_locked("compte-nouveau", CLIENT_IP)


def test_a_success_resets_the_pair_but_not_the_address(clock: list[float]) -> None:
    fail(FICTIONAL_LOGIN, CLIENT_IP, login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP - 1)
    login_throttle.reset(FICTIONAL_LOGIN, CLIENT_IP)
    login_throttle.register_failure(FICTIONAL_LOGIN, CLIENT_IP)
    assert not is_locked(FICTIONAL_LOGIN, CLIENT_IP)
    assert failures_of_address(CLIENT_IP) == login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP


def test_an_account_attacked_from_everywhere_is_never_locked(clock: list[float]) -> None:
    for number in range(login_throttle.ACCOUNT_ALERT_FAILURES + 5):
        login_throttle.register_failure(FICTIONAL_LOGIN, f"198.51.100.{number}")
    assert not is_locked(FICTIONAL_LOGIN, "192.0.2.1")


# --- par la route /token ---


def stored_user() -> UserInDB:
    return UserInDB(
        id=7,
        prenom="Alice",
        nom="Fictive",
        mail=FICTIONAL_LOGIN,
        ExplicitSecondaryK="Alice Fictive",
        main_role="etudiant",
        roles=["connected_user", "etudiant"],
        login=FICTIONAL_LOGIN,
        password=authenticate_lnm.password_hash.hash(FICTIONAL_PASSWORD),
    )


def post_login(password: str) -> int:
    form = {"username": FICTIONAL_LOGIN, "password": password}
    return int(TestClient(app).post("/token", data=form).status_code)


def test_the_route_locks_after_the_free_failures() -> None:
    with patch.object(authenticate_lnm, "get_user", return_value=stored_user()):
        statuses = [
            post_login("faux") for _ in range(login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP)
        ]
        assert set(statuses) == {UNAUTHORIZED}
        assert post_login("faux") == TOO_MANY_REQUESTS
        # Le bon mot de passe n'ouvre pas un compte verrouillé.
        assert post_login(FICTIONAL_PASSWORD) == TOO_MANY_REQUESTS


def test_the_route_counts_the_address_given_by_the_front() -> None:
    headers = {"X-Client-IP": OTHER_IP, "X-Internal-Token": "devine"}
    form = {"username": FICTIONAL_LOGIN, "password": "faux"}
    with patch.object(authenticate_lnm, "get_user", return_value=None):
        client = TestClient(app)
        for _ in range(login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP):
            client.post("/token", data=form, headers=headers)
    # Sans le secret du front, l'adresse annoncée est ignorée : le compteur est celui du pair.
    assert failures_of_address(OTHER_IP) == 0
    assert failures_of_address("testclient") == login_throttle.FREE_ATTEMPTS_PER_ACCOUNT_AND_IP


def test_a_failed_login_writes_no_login_mail_or_name_in_the_logs(
    capfd: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG")
    with (
        structlog.testing.capture_logs() as events,
        patch.object(authenticate_lnm, "get_user", return_value=stored_user()),
    ):
        post_login("faux")
        with patch.object(authenticate_lnm, "get_user", return_value=None):
            post_login("faux")
    written = f"{events}{caplog.text}{capfd.readouterr()}"
    for personal in (FICTIONAL_LOGIN, "Alice", "Fictive", "faux", CLIENT_IP, "testclient"):
        assert personal not in written
