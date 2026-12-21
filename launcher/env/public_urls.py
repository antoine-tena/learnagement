############################
# URLs publiques
############################


# Fronts exposés : clé URL -> (clé port, clé sous-domaine, clé protocole)
_FRONTS = {
    "FRONT_PHP_URL":  ("FRONT_PHP_PORT",  "FRONT_PHP_SUBDOMAIN",  "FRONT_PHP_PROTOCOL"),
    "FRONT_DASH_URL": ("FRONT_DASH_PORT", "FRONT_DASH_SUBDOMAIN", "DASH_PHP_PROTOCOL"),
}


def __require(env_vars: dict, key: str) -> str:
    """Retourne env_vars[key] ou lève une erreur explicite si la clé est absente/vide."""
    value = env_vars.get(key)
    if not value:
        raise ValueError(f"Variable d'environnement requise manquante pour construire les URLs : '{key}'")
    return str(value)


def __build_url(protocol: str, host: str, port: str | None = None) -> str:
    """Construit une URL, en omettant le port s'il est absent ou par défaut (80/443)."""
    if port:
        return f"{protocol}://{host}:{port}"
    return f"{protocol}://{host}"


def __public_urls(env_vars: dict, env: str) -> dict:
    """
    Calcule les URLs publiques réellement utilisables (protocole inclus) :

      dev / autres : http://<host>:<port>
      prod/local   : https://<host>:<port>          (accès par port, sans DNS)
      prod/domain  : https://<sous-domaine>.<DOMAIN> (INSTANCE_URL : https://<DOMAIN>)

    Doit être appelée sur les variables FINALES (après fusion avec .env_<env>.env),
    sinon un port surchargé par l'environnement spécifique serait ignoré.

    Retourne aussi les variables *_PROTOCOL, cohérentes avec les URLs.
    """
    is_prod = env == "prod"
    domain_mode = is_prod and env_vars.get("TRAEFIK_MODE") == "domain"
    protocol = "https" if is_prod else "http"

    urls = {"INSTANCE_PROTOCOL": protocol}

    if domain_mode:
        domain = __require(env_vars, "DOMAIN")
        urls["INSTANCE_URL"] = __build_url(protocol, domain)
    else:
        host = __require(env_vars, "INSTANCE_HOST")
        urls["INSTANCE_URL"] = __build_url(protocol, host, env_vars.get("INSTANCE_PORT"))

    for url_key, (port_key, subdomain_key, protocol_key) in _FRONTS.items():
        urls[protocol_key] = protocol
        if domain_mode:
            fqdn = f"{__require(env_vars, subdomain_key)}.{__require(env_vars, 'DOMAIN')}"
            urls[url_key] = __build_url(protocol, fqdn)
        else:
            urls[url_key] = __build_url(protocol,
                                        __require(env_vars, "INSTANCE_HOST"),
                                        __require(env_vars, port_key))
    return urls
