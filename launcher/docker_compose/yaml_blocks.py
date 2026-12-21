import json

from launcher.docker_compose.config import TRAEFIK_SERVICE, ComposeConfig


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
