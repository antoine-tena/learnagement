from collections.abc import Iterator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import app
from core.client_address import ProxySettings, client_address_from, proxy_settings
from core.rate_limit import LOGIN_RATE_LIMIT, limiter

TOKEN = "secret-partage-de-test"
SECRET = SecretStr(TOKEN)
# L'adresse du relais du port publié : dans le réseau des conteneurs, comme le front PHP.
PEER = "10.89.9.3"
TOO_MANY_REQUESTS = 429


def test_front_with_the_secret_gives_the_real_client() -> None:
    assert client_address_from(PEER, "203.0.113.7", TOKEN, SECRET) == "203.0.113.7"


def test_forged_header_through_the_published_port_is_ignored() -> None:
    # Venu du réseau des conteneurs mais sans le secret : l'en-tête ne compte pas.
    assert client_address_from(PEER, "198.51.100.1", None, SECRET) == PEER


def test_wrong_secret_is_ignored() -> None:
    assert client_address_from(PEER, "198.51.100.1", "devine", SECRET) == PEER


def test_without_a_configured_secret_the_header_is_never_read() -> None:
    assert client_address_from(PEER, "198.51.100.1", "", None) == PEER


def test_the_secret_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROXY_SHARED_SECRET", "depuis-env")
    assert ProxySettings().proxy_shared_secret == SecretStr("depuis-env")


@pytest.fixture
def login_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("PROXY_SHARED_SECRET", SECRET.get_secret_value())
    proxy_settings.cache_clear()
    limiter.reset()
    with patch("auth.authenticate.authenticate_lnm.login_for_access_token", side_effect=ValueError):
        yield TestClient(app, raise_server_exceptions=False, client=(PEER, 50000))
    limiter.reset()
    proxy_settings.cache_clear()


def login_statuses(client: TestClient, headers: dict[str, str], count: int) -> list[int]:
    form = {"username": "inconnu", "password": "faux"}
    return [client.post("/token", data=form, headers=headers).status_code for _ in range(count)]


def test_two_clients_behind_the_front_have_two_counters(login_client: TestClient) -> None:
    threshold = int(LOGIN_RATE_LIMIT.split("/")[0])
    first = {"X-Forwarded-For": "203.0.113.7", "X-Proxy-Token": SECRET.get_secret_value()}
    second = {"X-Forwarded-For": "203.0.113.8", "X-Proxy-Token": SECRET.get_secret_value()}
    assert login_statuses(login_client, first, threshold + 1)[-1] == TOO_MANY_REQUESTS
    assert TOO_MANY_REQUESTS not in login_statuses(login_client, second, 1)


def test_forging_the_header_does_not_change_the_counter(login_client: TestClient) -> None:
    threshold = int(LOGIN_RATE_LIMIT.split("/")[0])
    login_statuses(login_client, {"X-Forwarded-For": "198.51.100.1"}, threshold)
    assert login_statuses(login_client, {"X-Forwarded-For": "198.51.100.2"}, 1) == [
        TOO_MANY_REQUESTS
    ]
