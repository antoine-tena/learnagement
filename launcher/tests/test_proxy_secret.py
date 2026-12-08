"""Le secret partagé du front PHP et de l'API, produit par le lanceur."""

import pytest

from launcher import env


def test_a_new_instance_gets_a_random_proxy_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """La valeur du squelette est publique : elle ne doit jamais rester dans une instance."""
    monkeypatch.setattr(env, "ask", lambda *args, **kwargs: "test")
    monkeypatch.setattr(env, "get_local_ip_and_hostname", lambda: ("192.0.2.1", "test.invalid"))
    first = env.generate_base_env()["PROXY_SHARED_SECRET"]
    second = env.generate_base_env()["PROXY_SHARED_SECRET"]
    assert len(bytes.fromhex(first)) == 32
    assert first != second
