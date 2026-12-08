"""Les adresses dites au démarrage : les routes de Traefik, lues sur son API."""

import json

import pytest

from launcher import access_urls

ROUTERS = [
    {
        "provider": "docker",
        "status": "enabled",
        "tls": {},
        "rule": "Host(`www.a.org`) || Host(`www.b`)",
    },
    {"provider": "docker", "status": "enabled", "rule": "Host(`plain.a.org`)"},
    {"provider": "docker", "status": "disabled", "tls": {}, "rule": "Host(`off.a.org`)"},
    {"provider": "internal", "status": "enabled", "rule": "PathPrefix(`/api`)"},
    {"provider": "docker", "status": "enabled", "tls": {}, "rule": "PathPrefix(`/`)"},
]


def test_hosts_are_read_from_every_host_rule() -> None:
    rule = "Host(`a.fr`) || Host(`b.fr`, `c.fr`)"
    assert access_urls.extract_hosts(rule) == ["a.fr", "b.fr", "c.fr"]
    assert access_urls.extract_hosts("PathPrefix(`/`)") == []


@pytest.mark.parametrize("body", ["pas du json", '{"a": 1}', "[1, 2]"])
def test_an_unexpected_reply_gives_no_router(body: str) -> None:
    assert access_urls.parse_routers(body) == []


def test_only_active_routers_with_a_host_are_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(access_urls, "http_get", lambda url: (200, json.dumps(ROUTERS)))
    assert access_urls.traefik_urls() == [
        "http://plain.a.org",
        "https://www.a.org",
        "https://www.b",
    ]


def test_no_reply_from_traefik_means_it_is_not_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(access_urls, "http_get", lambda url: None)
    assert access_urls.is_traefik_up() is False
    assert access_urls.traefik_urls() == []


def test_the_api_of_traefik_is_only_read_on_the_machine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAEFIK_API_PORT", "18080")
    assert access_urls.traefik_api_url() == "http://127.0.0.1:18080"
