import logging
from pathlib import Path

import dotenv

from launcher.docker_compose.config import TRAEFIK_SERVICE, SOCKET_PROXY, ComposeConfig
from launcher.docker_compose.fronts import _gen_front_php, _gen_front_nextjs, _gen_front_dashplotly
from launcher.docker_compose.services import (
    _gen_head,
    _gen_data_mysql,
    _gen_phpmyadmin,
    _gen_backend_python,
    _gen_volumes,
    _gen_networks,
)
from launcher.docker_compose.traefik import (
    _gen_socket_proxy_tecnativa,
    _gen_reverse_proxy_traefik,
    _prepare_traefik_files,
)


# Chaque clé est la fonction génératrice (cfg -> texte) de sa partie du compose
docker_compose_parts = {
    "head":                   _gen_head,
    "socket_proxy_tecnativa": _gen_socket_proxy_tecnativa,
    "reverse_proxy_traefik":  _gen_reverse_proxy_traefik,
    "data_mysql":             _gen_data_mysql,
    "phpmyadmin":             _gen_phpmyadmin,
    "backend_python":         _gen_backend_python,
    "front_php":              _gen_front_php,
    "front_nextjs":           _gen_front_nextjs,
    "front_dashplotly":       _gen_front_dashplotly,
    "volumes":                _gen_volumes,
    "networks":               _gen_networks,
}


########################################
# Point d'entrée
########################################

def gen_docker_compose_yml(containers: list):
    dotenv.load_dotenv()
    cfg = ComposeConfig.from_env(containers)

    unknown = [c for c in containers if c not in docker_compose_parts]
    if unknown:
        raise ValueError(f"Conteneurs inconnus : {unknown}")

    # Pas de Traefik ni tecnativa en mode 'none'
    selected = [c for c in containers if c not in (TRAEFIK_SERVICE, SOCKET_PROXY)]
    if cfg.traefik:
        selected = [SOCKET_PROXY, TRAEFIK_SERVICE] + selected

    compose_dir = Path("deploy")   # plus de os.chdir : le script ne dépend plus du dossier courant
    parts = [
        docker_compose_parts["head"](cfg),
        *(docker_compose_parts[c](cfg) for c in selected),
        docker_compose_parts["volumes"](cfg),
        docker_compose_parts["networks"](cfg),
    ]

    if cfg.traefik:
        _prepare_traefik_files(cfg, compose_dir)

    (compose_dir / "docker-compose.yml").write_text("".join(parts), encoding="utf-8")
    logging.info(f"docker-compose.yml généré (env={cfg.env}, traefik_mode={cfg.mode}, traefik={cfg.traefik})")
