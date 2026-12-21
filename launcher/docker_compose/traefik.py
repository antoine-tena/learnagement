from pathlib import Path

from launcher.docker_compose.config import TRAEFIK_SERVICE, ComposeConfig
from launcher.docker_compose.yaml_blocks import (
    _svc,
    _block_short,
    _networks,
    _healthcheck,
    _depends_on,
)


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
