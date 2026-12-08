import runpy
from collections.abc import Iterator
from pathlib import Path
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
APP_FILE = Path(__file__).parents[1] / "app.py"


def test_front_with_the_secret_gives_the_real_client() -> None:
    assert client_address_from(PEER, "203.0.113.7", TOKEN, SECRET) == "203.0.113.7"


def test_forged_header_through_the_published_port_is_ignored() -> None:
    # Venu du réseau des conteneurs mais sans le secret : l'en-tête ne compte pas.
    assert client_address_from(PEER, "198.51.100.1", None, SECRET) == PEER


def test_wrong_secret_is_ignored() -> None:
    assert client_address_from(PEER, "198.51.100.1", "devine", SECRET) == PEER


def test_non_ascii_token_is_ignored() -> None:
    # Un en-tête HTTP se lit en latin-1 : n'importe qui peut envoyer un accent.
    assert client_address_from(PEER, "198.51.100.1", "deviné", SECRET) == PEER


def test_a_claimed_address_that_is_not_an_ip_is_ignored() -> None:
    # Le front est reconnu, mais une valeur qui n'est pas une adresse ne devient pas une clé.
    for claimed in ("pas-une-ip", "203.0.113.7, 198.51.100.1", "203.0.113.7:80"):
        assert client_address_from(PEER, claimed, TOKEN, SECRET) == PEER


def test_a_claimed_ipv6_address_is_written_in_its_canonical_form() -> None:
    assert client_address_from(PEER, " 2001:DB8:0:0::1 ", TOKEN, SECRET) == "2001:db8::1"


def test_without_a_configured_secret_the_header_is_never_read() -> None:
    assert client_address_from(PEER, "198.51.100.1", "", None) == PEER


def test_the_secret_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INTERNAL_PROXY_SECRET", "depuis-env")
    assert ProxySettings().internal_proxy_secret == SecretStr("depuis-env")


@pytest.fixture
def login_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("INTERNAL_PROXY_SECRET", SECRET.get_secret_value())
    proxy_settings.cache_clear()
    limiter.reset()
    with patch("auth.authenticate.authenticate_lnm.login_for_access_token", side_effect=ValueError):
        yield TestClient(app, raise_server_exceptions=False, client=(PEER, 50000))
    limiter.reset()
    proxy_settings.cache_clear()


def login_statuses(client: TestClient, headers: dict[str, str], count: int) -> list[int]:
    form = {"username": "inconnu", "password": "faux"}
    return [client.post("/token", data=form, headers=headers).status_code for _ in range(count)]


def test_the_server_leaves_the_forwarded_header_to_the_api() -> None:
    # Sinon uvicorn croit X-Forwarded-For de toute requête locale, sans le secret.
    with patch("init.init"), patch("uvicorn.run") as serve:
        runpy.run_path(str(APP_FILE), run_name="__main__")
    assert serve.call_args.kwargs["proxy_headers"] is False


def test_two_clients_behind_the_front_have_two_counters(login_client: TestClient) -> None:
    threshold = int(LOGIN_RATE_LIMIT.split("/")[0])
    first = {"X-Client-IP": "203.0.113.7", "X-Internal-Token": SECRET.get_secret_value()}
    second = {"X-Client-IP": "203.0.113.8", "X-Internal-Token": SECRET.get_secret_value()}
    assert login_statuses(login_client, first, threshold + 1)[-1] == TOO_MANY_REQUESTS
    assert TOO_MANY_REQUESTS not in login_statuses(login_client, second, 1)


def test_forging_the_header_does_not_change_the_counter(login_client: TestClient) -> None:
    threshold = int(LOGIN_RATE_LIMIT.split("/")[0])
    login_statuses(login_client, {"X-Client-IP": "198.51.100.1"}, threshold)
    assert login_statuses(login_client, {"X-Client-IP": "198.51.100.2"}, 1) == [TOO_MANY_REQUESTS]
