from launcher.docker_compose.config import ComposeConfig
from launcher.docker_compose.yaml_blocks import (
    _svc,
    _block_short,
    _networks,
    _ssl_volumes,
    _healthcheck,
    _depends_on,
    _ports,
)


########################################
# Générateurs : un par partie du compose
########################################

def _gen_head(cfg: ComposeConfig) -> str:
    return _svc(
        "# NEVER EDIT THIS FILE, IT IS SELF GENERATED",
        "",
        "services:",
        "",
    )


def _gen_data_mysql(cfg: ComposeConfig) -> str:
    return _svc(
        f"    data_mysql_{cfg.instance}:",
        f"        container_name: learnagement_data_mysql_{cfg.instance}",
        "        image: mysql:8.4",
        "        restart: always",
        _networks(cfg, "", "","back"),
        "        # NEVER SET PORTS FOR DB",
        "        command: --mysql-native-password=ON",
        "        env_file: ../.env",
        _block_short("environment", [
            "MYSQL_DATABASE=${MYSQL_DB}",
            "MYSQL_USER=${MYSQL_USER_LOGIN}",
            "MYSQL_PASSWORD=${MYSQL_USER_PASSWORD}",
            "MYSQL_ROOT_PASSWORD=${MYSQL_ROOT_PASSWORD}",
        ]),
        _block_short("volumes", [
            "../database/docker-entrypoint-initdb.d:/docker-entrypoint-initdb.d",
            "./data_mysql/conf.d:/etc/mysql/conf.d",
            f"learnagement_persistent_db_{cfg.instance}:/var/lib/mysql",
        ]),
        _healthcheck(["CMD", "mysqladmin", "ping", "-h", "127.0.0.1",
                      "-u${MYSQL_USER_LOGIN}", "-p${MYSQL_USER_PASSWORD}"], start_period="5s"),
    )


def _gen_phpmyadmin(cfg: ComposeConfig) -> str:
    return _svc(
        f"    phpmyadmin_{cfg.instance}:",
        f"        container_name: learnagement_phpmyadmin_{cfg.instance}",
        "        image: phpmyadmin",
        "        restart: always",
        "        env_file: ../.env",
        _networks(cfg, "", "", "back"),
        # Dans tous les modes (dev, local, domain) : jamais exposé via Traefik,
        # accessible uniquement depuis la machine hôte (à distance : tunnel SSH,
        # ssh -L <port>:127.0.0.1:PHPMYADMIN_PORT user@serveur)
        _ports(cfg, f"127.0.0.1:{cfg.pma_port}:{cfg.pma_docker_port}"),
        _block_short("environment", [
            f"PMA_HOST=data_mysql_{cfg.instance}",
            "RELATIONA_DISPLAY=D",
            f"APACHE_HTTP_PORT_NUMBER={cfg.pma_docker_port}",
        ]),
        _block_short("volumes", ["./phpmyadmin/config.user.inc.php:/etc/phpmyadmin/config.user.inc.php:ro"]),
        _depends_on(cfg, "data_mysql"),
    )


def _gen_backend_python(cfg: ComposeConfig) -> str:
    is_prod = cfg.env == "prod"
    target = "prod" if is_prod else "dev"  # un ENV inattendu ne casse pas le build

    volumes = _ssl_volumes(cfg, external=False)
    if not is_prod:
        volumes = [
            "../app/api:/app:ro",  # code monté en lecture seule
            f"learnagement_backend_python_venv_{cfg.instance}:/opt/venv",  # le venv survit aux recréations
            *volumes,
        ]
    return _svc(
        f"    backend_python_{cfg.instance}:",
        f"        container_name: learnagement_backend_python_{cfg.instance}",
        "        build:",
        "            context: ../app/api/container/",
        "            dockerfile: ../Containerfile",
        f"            target: {target}",
        "            additional_contexts:",
        "                os: ../app/api",
        "        env_file: ../.env",
        '        restart: "no"',
        _block_short("volumes", volumes),
        _networks(cfg, "", "", "back", "front"),
        _ports(cfg, f"127.0.0.1:{cfg.backend_port}:{cfg.backend_docker_port}"),
        #_environment(cfg),
        #_block("volumes", ["../app/api/:/app/", *_ssl_volumes(cfg, external=False)]),
        _depends_on(cfg, "data_mysql"),
        _healthcheck(["CMD", "curl", "-fk",
                      f"{cfg.instance_protocol}://127.0.0.1:{cfg.backend_docker_port}/health"],
                     start_period="10s"),
    )


def _gen_volumes(cfg: ComposeConfig) -> str:
    vols = [f"learnagement_persistent_db_{cfg.instance}:"]
    if cfg.env != "prod":
        vols.append(f"learnagement_backend_python_venv_{cfg.instance}:")
        vols.append(f"learnagement_front_dashplotly_venv_{cfg.instance}:")
    return "\nvolumes:\n" + "".join(f"    {v}\n" for v in vols)


def _gen_networks(cfg: ComposeConfig) -> str:
    ipam = (f"        ipam:\n            config:\n                - subnet: {cfg.front_subnet}\n                  ip_range: 172.28.0.128/25\n" if cfg.traefik else "")
    return f"""
networks:
    learnagement_socket_proxy_{cfg.instance}:
        internal: true
        
    # network to access to fronts (only fronts and backends on this network)
    learnagement_front_{cfg.instance}:
        name: learnagement_front_{cfg.instance}
        driver: bridge
{ipam}
     # network to access to back (only backends and data storages on this network)
    learnagement_back_{cfg.instance}:
        name: learnagement_back_{cfg.instance}
        driver: bridge
"""
