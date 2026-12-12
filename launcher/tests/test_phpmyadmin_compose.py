"""phpMyAdmin n'est joignable que depuis la machine, quel que soit le mode de Traefik."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from launcher import docker_compose as dc  # noqa: E402

PMA_PORT = "48080"
ENV = {
    "ENV": "prod", "INSTANCE_NAME": "t", "PHPMYADMIN_PORT": PMA_PORT, "PHPMYADMIN_DOCKER_PORT": "80",
    "DOMAIN": "learn.test", "ACME_EMAIL": "ops@learn.test", "INSTANCE_HOST": "10.0.0.1",
    "FRONT_SUBNET": "172.30.0.0/24", "TRAEFIK_FRONT_IP": "172.30.0.2",
    "FRONT_PHP_PORT": "48000", "FRONT_DASH_PORT": "48050",
}
CONTAINERS = ["reverse_proxy_traefik", "data_mysql", "phpmyadmin"]


@pytest.fixture(params=["none", "local", "domain"])
def cfg(request, monkeypatch):
    for key, value in {**ENV, "TRAEFIK_MODE": request.param}.items():
        monkeypatch.setenv(key, value)
    return dc.ComposeConfig.from_env(CONTAINERS)


def test_phpmyadmin_port_is_published_on_localhost_only(cfg):
    service = dc._gen_phpmyadmin(cfg)

    assert f'"127.0.0.1:{PMA_PORT}:80"' in service
    assert f'"{PMA_PORT}:' not in service


def test_phpmyadmin_has_no_traefik_route(cfg):
    assert "traefik.http" not in dc._gen_phpmyadmin(cfg)


def test_traefik_does_not_publish_the_phpmyadmin_port(cfg):
    assert f"{PMA_PORT}:{PMA_PORT}" not in dc._gen_reverse_proxy_traefik(cfg)
    assert "phpmyadmin" not in cfg.local_ports()
