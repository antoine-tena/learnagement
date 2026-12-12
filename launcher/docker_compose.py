# docker_compose.py

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

import dotenv

TRAEFIK_MODES = ("none", "local", "domain")
TRAEFIK_SERVICE = "reverse_proxy_traefik"
SOCKET_PROXY = "socket_proxy_tecnativa"

########################################
# Configuration (lue une seule fois)
########################################

@dataclass(frozen=True)
class ComposeConfig:
    instance: str
    env: str
    mode: str          # none | local | domain
    traefik: bool      # Traefik effectivement présent dans le compose
    traefik_api_port: str
    domain: str
    acme_email: str
    acme_staging: bool
    pma_port: str
    pma_docker_port: str
    backend_port: str
    backend_docker_port: str
    instance_protocol: str
    instance_host: str
    ssl_internal_dir: str
    docker_ssl_internal_dir: str
    ssl_external_dir: str
    docker_ssl_external_dir: str
    php_port: str
    php_docker_port: str
    php_protocol: str
    nextauth_port: str
    nextauth_docker_port: str
    dash_port: str
    dash_docker_port: str
    dash_protocol:str
    front_subnet: str
    traefik_front_ip: str
    phpmyadmin_port: str

    @classmethod
    def from_env(cls, containers: list) -> "ComposeConfig":
        envs = os.getenv
        env = envs("ENV", "dev")
        # Par défaut : dev -> pas de Traefik, sinon prod en test local
        mode = (envs("TRAEFIK_MODE") or ("none" if env == "dev" else "local")).strip().lower()

        if mode != "none" and TRAEFIK_SERVICE not in containers:
            logging.warning(f"TRAEFIK_MODE={mode} mais '{TRAEFIK_SERVICE}' absent de la liste des conteneurs : mode 'none' appliqué")

        if envs("ACME_STAGING") and envs("TRAEFIK_MODE") == "domain":
            logging.warning(f"TRAEFIK_MODE={mode} and ACME_STAGING={envs('ACME_STAGING')}")

        cfg = cls(
            instance=envs("INSTANCE_NAME"),
            env=env,
            mode=mode,
            traefik=(mode != "none" and TRAEFIK_SERVICE in containers),
            traefik_api_port=envs("TRAEFIK_API_PORT"),
            domain=envs("DOMAIN", "localhost"),
            acme_email=envs("ACME_EMAIL", ""),
            acme_staging=envs("ACME_STAGING", "false").strip().lower() in ("1", "true", "yes", "on"),
            pma_port=envs("PHPMYADMIN_PORT"),
            pma_docker_port=envs("PHPMYADMIN_DOCKER_PORT"),
            backend_port=envs("BACKEND_PYTHON_PORT"),
            backend_docker_port=envs("BACKEND_PYTHON_DOCKER_PORT"),
            instance_protocol=envs("INSTANCE_PROTOCOL"),
            instance_host=envs("INSTANCE_HOST"),
            ssl_internal_dir=envs("SSL_INTERNAL_DIR"),
            docker_ssl_internal_dir=envs("DOCKER_SSL_INTERNAL_DIR"),
            ssl_external_dir=envs("SSL_EXTERNAL_DIR"),
            docker_ssl_external_dir=envs("DOCKER_SSL_EXTERNAL_DIR"),
            php_port=envs("FRONT_PHP_PORT"),
            php_docker_port=envs("FRONT_PHP_DOCKER_PORT"),
            php_protocol=envs("FRONT_PHP_PROTOCOL"),
            nextauth_port=envs("FRONT_NEXTAUTH_PORT"),
            nextauth_docker_port=envs("FRONT_NEXTAUTH_DOCKER_PORT"),
            dash_port=envs("FRONT_DASH_PORT"),
            dash_docker_port=envs("FRONT_DASH_DOCKER_PORT"),
            dash_protocol=envs("FRONT_DASH_PROTOCOL"),
            front_subnet=envs("FRONT_SUBNET"),
            traefik_front_ip=envs("TRAEFIK_FRONT_IP"),
            phpmyadmin_port=envs("PHPMYADMIN_PORT"),
        )
        cfg.validate(containers)
        return cfg

    def validate(self, containers: list) -> None:
        if self.mode not in TRAEFIK_MODES:
            raise ValueError(f"TRAEFIK_MODE='{self.mode}' invalide, valeurs possibles : {TRAEFIK_MODES}")
        if self.mode == "domain":
            if self.domain in ("", "localhost") or self.domain.endswith(".localhost"):
                raise ValueError("TRAEFIK_MODE=domain nécessite un vrai DOMAIN (pas localhost)")
            if not self.acme_email:
                raise ValueError("TRAEFIK_MODE=domain nécessite ACME_EMAIL")
        if self.traefik:
            import ipaddress
            try:
                if ipaddress.ip_address(self.traefik_front_ip) not in ipaddress.ip_network(self.front_subnet):
                    raise ValueError
            except ValueError:
                raise ValueError(
                    "FRONT_SUBNET / TRAEFIK_FRONT_IP manquants, invalides ou incohérents (requis avec Traefik)")

# --- ComposeConfig : méthode utilitaire ---
    def local_ports(self) -> dict[str, str]:
        """Ports d'accès direct (mode local uniquement) : service -> port publié.
        phpMyAdmin n'en fait pas partie : il n'est jamais exposé via Traefik."""
        if self.mode != "local":
            return {}
        return {
            "front_php":        self.php_port,
            "front_dashplotly": self.dash_port,
        }

########################################
# Helpers de génération YAML
########################################

def _svc(*lines: str) -> str:
    """Assemble les lignes d'un service en ignorant les blocs vides."""
    return "\n" + "\n".join(l for l in lines if l) + "\n"


def _list(items: list, indent: int = 12) -> str:
    pad = " " * indent
    return "\n".join(f'{pad}- "{item}"' for item in items)


def _block_short(key: str, items: list) -> str:
    """'        key:' suivi de la liste, ou chaîne vide si la liste est vide."""
    return f"        {key}:\n{_list(items)}" if items else ""

def _mapping_block(key: str, mapping: dict, indent: int = 8) -> str:
    """
    Rend un bloc `key:` au format mapping (long syntax).

    - mapping vide / None  →  `key: {}`
    - sinon               →  `key:` suivi des entrées indentées de 4 espaces

    `indent` = indentation du `key:` (8 par défaut, niveau service).
    """
    pad = " " * indent
    pad_inner = " " * (indent + 4)
    if not mapping:
        return f"{pad}{key}: {{}}"
    lines = [f"{pad}{key}:"]
    for name, options in mapping.items():
        opts = options or {}
        if not opts:
            lines.append(f"{pad_inner}{name}: {{}}")
        else:
            lines.append(f"{pad_inner}{name}:")
            for k, v in opts.items():
                lines.append(f"{pad_inner}    {k}: {v}")
    return "\n".join(lines)

def _block_mapping(key: str, mapping: dict, indent: int = 8) -> str:
    """'        key:' suivi des entrées mapping, ou chaîne vide si vide."""
    return _mapping_block(key, mapping, indent) if mapping else ""

# def _networks(cfg: ComposeConfig, ip_net:str|None=None, ip:str|None=None, *names: str) -> str:
#     networks=[]
#     for  n in names:
#         networks.append(f"learnagement_{n}_{cfg.instance}")
#         if ip_net and ip and ip_net == n:
#             networks.append(f"    ipv4_address: {ip}")
#     return _block_short("networks", networks)
def _networks(
    cfg: ComposeConfig,
    ip_net: str | None = None,
    ip: str | None = None,
    *names: str,
) -> str:
    networks: dict[str, dict | None] = {}
    for n in names:
        full_name = f"learnagement_{n}_{cfg.instance}"
        if ip_net and ip and ip_net == n:
            networks[full_name] = {"ipv4_address": ip}
        else:
            networks[full_name] = None
    return _block_mapping("networks", networks)

def _environment(cfg: ComposeConfig, *extra: str) -> str:
    return _block_short("environment", [f"INSTANCE_NAME={cfg.instance}", f"ENV={cfg.env}", *extra])


def _ssl_volumes(cfg: ComposeConfig, internal=True, external=True) -> list:
    vols = []
    if internal:
        vols.append(f"../{cfg.ssl_internal_dir}:{cfg.docker_ssl_internal_dir}:ro")
    if external:
        vols.append(f"../{cfg.ssl_external_dir}:{cfg.docker_ssl_external_dir}:ro")
    return vols


def _healthcheck(test: list, start_period: str | None = None, retries: int = 55) -> str:
    lines = ["        healthcheck:", f"            test: {json.dumps(test)}"]
    if start_period:
        lines.append(f"            start_period: {start_period}")
    lines += ["            interval: 5s", "            timeout: 5s", f"            retries: {retries}"]
    return "\n".join(lines)


def _depends_on(cfg: ComposeConfig, *services: str, traefik: bool = False) -> str:
    deps = []
    if traefik and cfg.traefik:
        deps.append(f"{TRAEFIK_SERVICE}_{cfg.instance}")
    deps += [f"{s}_{cfg.instance}" for s in services]
    if not deps:
        return ""
    body = "\n".join(f"            {d}:\n                condition: service_healthy" for d in deps)
    return "        depends_on:\n" + body


def _ports(cfg: ComposeConfig, mapping: str, only_without_traefik: bool = False) -> str:
    """Publie un port. Si only_without_traefik, le service n'est joignable que via Traefik quand il est actif."""
    if only_without_traefik and cfg.traefik:
        return ""
    return _block_short("ports", [mapping])

def _traefik_labels(cfg, name, subdomain, port, scheme) -> str:
    if not cfg.traefik:
        return ""
    router = f"{name}_{cfg.instance}"
    rules = [f"`{subdomain}.{cfg.domain}`", f"`{subdomain}.{cfg.instance_host}`"]
    labels = [
        "traefik.enable=true",
        f"traefik.http.routers.{router}.rule={' || '.join(f'Host({r})' for r in rules)}",
        f"traefik.http.routers.{router}.entrypoints=websecure",
        f"traefik.http.routers.{router}.tls=true",
        f"traefik.http.services.{router}.loadbalancer.server.port={port}",
        f"traefik.http.services.{router}.loadbalancer.server.scheme={scheme}",
    ]
    if scheme == "https":
        labels.append(f"traefik.http.services.{router}.loadbalancer.serversTransport=insecure@file")
    if cfg.mode == "domain":
        labels.append(f"traefik.http.routers.{router}.tls.certresolver=myresolver")

    # --- Double entrée : accès direct par port (mode local uniquement) ---
    if name in cfg.local_ports():
        r_port = f"{router}_port"
        labels += [
            f"traefik.http.routers.{r_port}.rule=PathPrefix(`/`)",
            f"traefik.http.routers.{r_port}.entrypoints=ep_{name}",
            f"traefik.http.routers.{r_port}.tls=true",
            f"traefik.http.routers.{r_port}.service={router}",   # réutilise le même service
        ]
    return _block_short("labels", labels)


def _traefik_command(cfg: ComposeConfig) -> list:
    cmd = [
        "--ping=true",
        "--api.insecure=true",
        f"--entrypoints.traefik.address=:8080",
        "--providers.docker=true",
        f"--providers.docker.endpoint=tcp://socket_proxy_{cfg.instance}:2375",
        "--providers.docker.exposedbydefault=false",
        "--providers.file.directory=/etc/traefik/dynamic",
        "--providers.file.watch=true",
        "--entrypoints.web.address=:80",
        "--entrypoints.websecure.address=:443",
        "--entrypoints.web.http.redirections.entrypoint.to=websecure",
        "--entrypoints.web.http.redirections.entrypoint.scheme=https",
    ]
    for name, port in cfg.local_ports().items():
        cmd.append(f"--entrypoints.ep_{name}.address=:{port}")
    if cfg.mode == "domain":
        cmd += [
            f"--certificatesresolvers.myresolver.acme.email={cfg.acme_email}",
            "--certificatesresolvers.myresolver.acme.storage=/letsencrypt/acme.json",
            "--certificatesresolvers.myresolver.acme.httpchallenge.entrypoint=web",
        ]
        if cfg.acme_staging:
            cmd.append("--certificatesresolvers.myresolver.acme.caserver="
                       "https://acme-staging-v02.api.letsencrypt.org/directory")
    return cmd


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

# --- socket proxy :
def _gen_socket_proxy_tecnativa(cfg: ComposeConfig) -> str:
    image = getattr(cfg, "socket_proxy_image", "tecnativa/docker-socket-proxy:latest")
    swarm = getattr(cfg, "swarm", False)

    envs = ["CONTAINERS=1"]                      # KEY=value, pas "KEY: value"
    if swarm:
        envs += ["SERVICES=1", "TASKS=1", "NETWORKS=1", "SWARM=1"]
    envs += ["POST=0"]

    return _svc(
        f"    socket_proxy_{cfg.instance}:",
        f"        image: {image}",
        f"        container_name: socket_proxy_tecnativa_{cfg.instance}",
        "        restart: unless-stopped",
        _block_short("environment", envs),
        "        volumes:",
        "            - /var/run/docker.sock:/var/run/docker.sock:ro",
        _networks(cfg, "", "", "socket_proxy"),
        "        read_only: true",
        "        tmpfs:",
        "            - /run",
        "            - /tmp",
        "        security_opt:",
        "            - no-new-privileges:true",
        # /_ping est autorisé par défaut par le proxy ; wget est fourni par busybox (alpine) mais gène du bruit dans les logs
        _healthcheck(["CMD", "wget", "-q", "--spider", "http://127.0.0.1:2375/_ping"], retries=20),
        #_healthcheck(["CMD", "nc", "-z", "127.0.0.1", "2375"], retries=20),
    )

# --- Traefik :
def _gen_reverse_proxy_traefik(cfg: ComposeConfig) -> str:
    volumes = ["./traefik:/etc/traefik/dynamic:ro"]      # docker.sock retiré
    if cfg.mode == "domain":
        volumes.append("./letsencrypt:/letsencrypt")
    if cfg.mode == "local":
        volumes.append("../certs/traefik:/certs:ro")
    ports = ["80:80", "443:443", f"127.0.0.1:{cfg.traefik_api_port}:8080"]
    ports += [f"{p}:{p}" for p in cfg.local_ports().values()]
    return _svc(
        f"    {TRAEFIK_SERVICE}_{cfg.instance}:",
        "        image: traefik:v3.7",
        f"        container_name: learnagement_{TRAEFIK_SERVICE}_{cfg.instance}",
        _block_short("command", _traefik_command(cfg)),
        #_block_short("ports", ["80:80", "443:443", f"127.0.0.1:{cfg.traefik_api_port}:8080"]),
        _block_short("ports", ports),
        _block_short("volumes", volumes),
        _networks(cfg, "front", f"{cfg.traefik_front_ip}", "front", "back", "socket_proxy"),
        "        restart: unless-stopped",
        _depends_on(cfg, "socket_proxy"),               # ni traefik=True, ni data_mysql
        _healthcheck(["CMD", "traefik", "healthcheck", "--ping"], retries=20),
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
        "            dockerfile: Containerfile",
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
        "            dockerfile: Containerfile",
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
        "            context: ../lab/javascript/nextjs/container",
        "            dockerfile: Containerfile",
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
        "            dockerfile: Containerfile",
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
# Fichiers annexes de Traefik
########################################

def _prepare_traefik_files(cfg: ComposeConfig, compose_dir: Path) -> None:
    (compose_dir / "traefik").mkdir(parents=True, exist_ok=True)
    if cfg.mode == "domain":
        (compose_dir / "letsencrypt").mkdir(parents=True, exist_ok=True)
    if cfg.mode == "local":
        Path("certs/traefik").mkdir(parents=True, exist_ok=True)

    lines = [
        "http:",
        "  serversTransports:",
        "    insecure:",
        "      insecureSkipVerify: true",
    ]

    # Mode local : certificat signé par la CA locale.
    # defaultCertificate est indispensable pour l'accès par IP:port
    # (pas de SNI, donc Traefik sert le certificat par défaut).
    if cfg.mode == "local" and Path("certs/traefik/local.pem").exists() \
            and Path("certs/traefik/local-key.pem").exists():
        lines += [
            "tls:",
            "  stores:",
            "    default:",
            "      defaultCertificate:",
            "        certFile: /certs/local.pem",
            "        keyFile: /certs/local-key.pem",
            "  certificates:",
            "    - certFile: /certs/local.pem",
            "      keyFile: /certs/local-key.pem",
        ]

    (compose_dir / "traefik" / "dynamic.yml").write_text("\n".join(lines) + "\n", encoding="utf-8")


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

