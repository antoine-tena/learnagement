"""Les URL publiques de l'instance, calculées une fois selon l'environnement et le mode Traefik.

- dev : `http://<hôte>:<port>`, un port publié par front ;
- prod en mode `local` : `https://<hôte>:<port>`, l'accès par le port que Traefik publie, sans DNS ;
- prod en mode `domain` : `https://<sous-domaine>.<DOMAIN>` (`INSTANCE_URL` : `https://<DOMAIN>`).

`INSTANCE_URL` porte toujours le protocole : le front PHP et les tableaux de bord s'en servent tel
quel, sans le recomposer.
"""

from launcher.config import PROD_ENV

type EnvVars = dict[str, str]

DEFAULT_PORTS = {"http": "80", "https": "443"}
DOMAIN_MODE = "domain"
# Les fronts exposés : clé de l'URL → (clé du port, clé du sous-domaine, clé du protocole)
FRONTS = {
    "FRONT_PHP_URL": ("FRONT_PHP_PORT", "FRONT_PHP_SUBDOMAIN", "FRONT_PHP_PROTOCOL"),
    "FRONT_DASH_URL": ("FRONT_DASH_PORT", "FRONT_DASH_SUBDOMAIN", "FRONT_DASH_PROTOCOL"),
}


def require(env_vars: EnvVars, key: str) -> str:
    """La valeur de `key`, ou une erreur qui dit ce qui manque."""
    value = env_vars.get(key)
    if not value:
        raise ValueError(f"Variable requise pour construire les URL publiques : '{key}'")
    return value


def build_url(protocol: str, host: str, port: str | None = None) -> str:
    """Une URL, sans le port quand il manque ou que c'est celui du protocole."""
    if port and port != DEFAULT_PORTS[protocol]:
        return f"{protocol}://{host}:{port}"
    return f"{protocol}://{host}"


def is_domain_mode(env_vars: EnvVars, env: str) -> bool:
    return env == PROD_ENV and env_vars.get("TRAEFIK_MODE") == DOMAIN_MODE


def public_urls(env_vars: EnvVars, env: str) -> EnvVars:
    """Les URL publiques et les protocoles qui vont avec.

    À appeler sur les variables finales, après les valeurs de l'environnement : un port que
    `.env_<env>.env` change doit changer l'URL.
    """
    protocol = "https" if env == PROD_ENV else "http"
    is_domain = is_domain_mode(env_vars, env)
    host = require(env_vars, "DOMAIN" if is_domain else "INSTANCE_HOST")
    instance_port = None if is_domain else env_vars.get("INSTANCE_PORT")
    urls = {
        "INSTANCE_PROTOCOL": protocol,
        "INSTANCE_URL": build_url(protocol, host, instance_port),
    }
    for url_key, (port_key, subdomain_key, protocol_key) in FRONTS.items():
        urls[protocol_key] = protocol
        if is_domain:
            fqdn = f"{require(env_vars, subdomain_key)}.{host}"
            urls[url_key] = build_url(protocol, fqdn)
        else:
            urls[url_key] = build_url(protocol, host, require(env_vars, port_key))
    return urls
