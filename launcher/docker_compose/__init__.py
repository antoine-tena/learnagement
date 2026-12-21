# docker_compose.py

"""Paquet de génération de deploy/docker-compose.yml."""

from launcher.docker_compose.config import TRAEFIK_MODES, TRAEFIK_SERVICE, SOCKET_PROXY, ComposeConfig
from launcher.docker_compose.generate import docker_compose_parts, gen_docker_compose_yml
from launcher.docker_compose.services import _gen_phpmyadmin
from launcher.docker_compose.traefik import _gen_reverse_proxy_traefik
