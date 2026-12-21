from launcher.docker_compose.config import ComposeConfig
from launcher.docker_compose.traefik import _traefik_labels
from launcher.docker_compose.yaml_blocks import (
    _svc,
    _block_short,
    _networks,
    _environment,
    _ssl_volumes,
    _healthcheck,
    _depends_on,
    _ports,
)


def _gen_front_php(cfg: ComposeConfig) -> str:
    is_prod = cfg.env == "prod"
    volumes = [
        "./log/php:/var/log/apache2",
        "../app/web/container/lnm-php.ini:/usr/local/etc/php/conf.d/lnm-php.ini:ro",
        *_ssl_volumes(cfg),
    ]
    if not is_prod:
        volumes.insert(0, "../app/web:/var/www/html")
    return _svc(
        f"    front_php_{cfg.instance}:",
        f"        container_name: learnagement_php_{cfg.instance}",
        #"        build: ../app/web/container/",
        "        build:",
        "            context: ../app/web/container/",
        "            dockerfile: ../Containerfile",
        f"            target: {'prod' if is_prod else 'dev'}",
        "            additional_contexts:",
        "                os: ../app/web",
        "        restart: always",
        "        env_file: ../.env",
        _block_short("environment", [f"TRUSTED_PROXY_IPS={cfg.traefik_front_ip if cfg.traefik else ''}"]),
        _networks(cfg, "", "", "front"),
        _ports(cfg, f"{cfg.php_port}:{cfg.php_docker_port}", only_without_traefik=True),
        _traefik_labels(cfg, "front_php", "www", cfg.php_docker_port, cfg.php_protocol),
        #_environment(cfg),
        _block_short("volumes", volumes),
        # _block("volumes", [
        #     "../app/web:/var/www/html",
        #     "./log/php:/var/log/apache2",
        #     "../app/web/container/lnm-php.ini:/usr/local/etc/php/conf.d/lnm-php.ini",
        #     *_ssl_volumes(cfg),
        # ]),
        _depends_on(cfg, "backend_python", traefik=True),
        _healthcheck(["CMD", "curl", "-fk",
                      f"{cfg.php_protocol}://127.0.0.1:{cfg.php_docker_port}/health"],
                     start_period="10s"),
    )


def _gen_front_nextjs(cfg: ComposeConfig) -> str:
    js = (f"fetch('http://127.0.0.1:{cfg.nextauth_docker_port}/health')"
          ".then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))")
    return _svc(
        f"    front_nextjs_{cfg.instance}:",
        f"        container_name: learnagement_nextjs_{cfg.instance}",
        "        build:",
        "            context: ../lab/javascript/nextjs/container/",
        "            dockerfile: ../Containerfile",
        "        restart: always",
        "        env_file: ../.env",
        _networks(cfg, "", "", "front"),
        _ports(cfg, f"{cfg.nextauth_port}:{cfg.nextauth_docker_port}", only_without_traefik=True),
        _environment(cfg),
        _block_short("volumes", [
            "../lab/javascript/nextjs:/app/",
            "../lab/javascript/nextjs/node_modules:/app/node_modules",
            *_ssl_volumes(cfg),
        ]),
        _depends_on(cfg, "backend_python"),
        _healthcheck(["CMD", "node", "-e", js], start_period="30s"),
    )


def _gen_front_dashplotly(cfg: ComposeConfig) -> str:
    is_prod = cfg.env == "prod"
    target = "prod" if is_prod else "dev"  # un ENV inattendu ne casse pas le build

    volumes = _ssl_volumes(cfg)
    # ToDo temporary data files must be removed
    volumes = [
        "../app/dashboards/data/:/data/:ro",
        *volumes,
    ]
    if not is_prod:
        volumes = [
            "../app/dashboards:/app",  # code monté en lecture seule
            f"learnagement_front_dashplotly_venv_{cfg.instance}:/opt/venv",  # le venv survit aux recréations
            *volumes,
        ]

    return _svc(
        f"    front_dashplotly_{cfg.instance}:",
        f"        container_name: learnagement_python_web_server_{cfg.instance}",
        #"        build: ../app/dashboards/container/",
        "        build:",
        "            context: ../app/dashboards/container/",
        "            dockerfile: ../Containerfile",
        f"            target: {target}",
        "            additional_contexts:",
        "                os: ../app/dashboards",
        "        restart: always",
        "        env_file: ../.env",
        _block_short("volumes", volumes),
        _networks(cfg, "", "", "front"),
        _ports(cfg, f"{cfg.dash_port}:{cfg.dash_docker_port}", only_without_traefik=True),
        _traefik_labels(cfg, "front_dashplotly", "dash", cfg.dash_docker_port, cfg.dash_protocol),
        #_environment(cfg),
        # _block("volumes", [
        #     "../app/dashboards/:/app/",
        #     "../app/dashboards/data/:/data/",
        #     *_ssl_volumes(cfg),
        # ]),
        _depends_on(cfg, "backend_python"),
        _healthcheck(["CMD", "curl", "-fk",
                      f"{cfg.php_protocol}://127.0.0.1:{cfg.dash_docker_port}/health"],
                     start_period="10s"),
    )
