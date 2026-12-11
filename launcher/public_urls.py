"""Les URL publiques de l'instance, calculées une fois selon l'environnement et le mode Traefik.

- dev : `http://<hôte>:<port>`, un port publié par front ;
- prod en mode `local` : `https://<hôte>:<port>`, l'accès par le port que Traefik publie, sans DNS ;
- prod en mode `domain` : le web sur `https://<sous-domaine>.<DOMAIN>`, les tableaux de bord sous
  son chemin `/dash` pour que le cookie de session les suive (`INSTANCE_URL` : `https://<DOMAIN>`).

`INSTANCE_URL` porte toujours le protocole : le front PHP et les tableaux de bord s'en servent tel
quel, sans le recomposer.
"""

from launcher.config import PROD_ENV

type EnvVars = dict[str, str]

DEFAULT_PORTS = {"http": "80", "https": "443"}
DOMAIN_MODE = "domain"
# Le chemin des tableaux de bord sous le web, que Traefik leur route (app/dashboards/compose.yaml)
DASHBOARDS_PATH = "/dash"
# Les fronts exposés : clé de l'URL → (clé du port, clé du protocole)
FRONTS = {
    "FRONT_PHP_URL": ("FRONT_PHP_PORT", "FRONT_PHP_PROTOCOL"),
    "FRONT_DASH_URL": ("FRONT_DASH_PORT", "FRONT_DASH_PROTOCOL"),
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
    https_port = env_vars.get("TRAEFIK_HTTPS_PORT")
    domain_port = https_port if https_port and https_port != DEFAULT_PORTS["https"] else None
    instance_port = domain_port if is_domain else env_vars.get("INSTANCE_PORT")
    urls = {
        "INSTANCE_PROTOCOL": protocol,
        "INSTANCE_URL": build_url(protocol, host, instance_port),
    }
    for url_key, (port_key, protocol_key) in FRONTS.items():
        urls[protocol_key] = protocol
        if not is_domain:
            urls[url_key] = build_url(protocol, host, require(env_vars, port_key))
    if is_domain:
        web = build_url(protocol, f"{require(env_vars, 'FRONT_PHP_SUBDOMAIN')}.{host}", domain_port)
        urls |= {"FRONT_PHP_URL": web, "FRONT_DASH_URL": web + DASHBOARDS_PATH}
    realm = env_vars.get("OIDC_REALM") or "learnagement"
    kc_docker_port = env_vars.get("KEYCLOAK_DOCKER_PORT") or "8080"
    instance_name = env_vars.get("INSTANCE_NAME") or env
    oidc_internal = (
        f"http://learnagement_keycloak_{instance_name}:{kc_docker_port}/auth/realms/{realm}"
    )
    if is_domain:
        oidc_issuer = f"{urls['FRONT_PHP_URL']}/auth/realms/{realm}"
    else:
        kc_port = env_vars.get("KEYCLOAK_PORT") or "8082"
        oidc_issuer = f"{build_url(protocol, host, kc_port)}/auth/realms/{realm}"
    urls |= {
        "OIDC_ISSUER": oidc_issuer,
        "OIDC_INTERNAL_URL": oidc_internal,
        "OIDC_REDIRECT_URI": f"{urls['FRONT_PHP_URL']}/oidc-callback",
    }
    return urls


def former_dashboards_url(env_vars: EnvVars) -> str:
    """L'adresse que les instances en mode `domain` donnaient à Dash : son propre sous-domaine."""
    subdomain = env_vars.get("FRONT_DASH_SUBDOMAIN") or "dash"
    return build_url("https", f"{subdomain}.{env_vars.get('DOMAIN', '')}")
