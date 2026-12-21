import logging
import os
from dataclasses import dataclass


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
