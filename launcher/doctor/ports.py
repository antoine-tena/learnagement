"""Les ports que l'instance publiera, et qui les tient déjà."""

from pathlib import Path

from launcher.config import CONTAINERS
from launcher.doctor.context import DoctorContext
from launcher.doctor.finding import Finding, Level
from launcher.doctor.holders import process_on_port, published_ports
from launcher.doctor.probe import PORT_BUSY, PORT_DENIED

PRIVILEGED_PORT_SETTING = Path("/proc/sys/net/ipv4/ip_unprivileged_port_start")
# Les variables de port de chaque conteneur ; `direct` : seulement sans Traefik, qui sinon les sert
_PUBLISHED = {
    "backend": ("BACKEND_PYTHON_PORT",),
    "phpmyadmin": ("PHPMYADMIN_PORT",),
    "frontend": ("FRONT_NEXTAUTH_PORT",),
    "assistant": ("ASSISTANT_PORT",),
    "glitchtip": ("GLITCHTIP_PORT",),
    "ai_service": ("AI_SERVICE_PORT",),
}
_PUBLISHED_DIRECT = {
    "web": ("FRONT_PHP_PORT",),
    "dashboards": ("FRONT_DASH_PORT",),
    "keycloak": ("KEYCLOAK_PORT",),
}
_TRAEFIK_PORTS = ("TRAEFIK_HTTP_PORT", "TRAEFIK_HTTPS_PORT", "TRAEFIK_API_PORT")
_TRAEFIK_LOCAL_PORTS = ("FRONT_PHP_PORT", "FRONT_DASH_PORT")
_MODE_NONE = "none"


def _traefik_mode(context: DoctorContext) -> str:
    if "traefik" not in CONTAINERS.get(context.env_name, []):
        return _MODE_NONE
    return context.settings.get("TRAEFIK_MODE", "").strip().lower() or "local"


def _variables(context: DoctorContext) -> list[str]:
    containers = CONTAINERS.get(context.env_name, [])
    mode = _traefik_mode(context)
    by_container = dict(_PUBLISHED)
    if context.is_prod:
        by_container.pop("assistant")
    if mode == _MODE_NONE:
        by_container |= _PUBLISHED_DIRECT
    names = [name for container in containers for name in by_container.get(container, ())]
    if mode != _MODE_NONE:
        names += _TRAEFIK_PORTS
    if mode == "local":
        names += _TRAEFIK_LOCAL_PORTS
        names += ("KEYCLOAK_PORT",) if "keycloak" in containers else ()
    return names


def needed_ports(context: DoctorContext) -> dict[int, str]:
    """Chaque port à publier et la variable du `.env` qui le règle."""
    settings = context.settings
    return {
        int(settings[name]): name
        for name in _variables(context)
        if settings.get(name, "").isdigit()
    }


def _is_own(context: DoctorContext, container: str) -> bool:
    return container.endswith(f"_{context.instance_name}") and (
        container.startswith(("learnagement_", "socket_proxy_"))
    )


def _container_finding(context: DoctorContext, port: int, name: str, holder: str) -> Finding:
    message = f"Le port {port} ({name}) est pris par le conteneur « {holder} »."
    fix = f"{context.engine_command[0]} stop {holder}  (ou changer {name} dans .env)"
    return Finding(Level.BLOCKING, message, fix)


def _process_finding(context: DoctorContext, port: int, name: str) -> Finding:
    holder = process_on_port(context, port)
    if holder is None:
        message = f"Le port {port} ({name}) est pris par un programme d'un autre utilisateur."
        look = f"sudo ss -ltnp 'sport = :{port}'"
        look = f"sudo lsof -nP -iTCP:{port}" if context.platform == "darwin" else look
        return Finding(Level.BLOCKING, message, f"{look}  (ou changer {name} dans .env)")
    program, pid = holder
    stop = f"taskkill /PID {pid} /F" if context.platform == "win32" else f"kill {pid}"
    message = f"Le port {port} ({name}) est pris par le programme « {program} » (PID {pid})."
    return Finding(Level.BLOCKING, message, f"{stop}  (ou changer {name} dans .env)")


def _is_below_unprivileged(context: DoctorContext, port: int) -> bool:
    """Podman sans root ne peut pas publier un port sous ce seuil du noyau (Linux)."""
    if context.platform != "linux" or not context.is_podman:
        return False
    try:
        return port < int(PRIVILEGED_PORT_SETTING.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False


def _check_port(
    context: DoctorContext, port: int, name: str, holders: dict[int, str]
) -> Finding | None:
    holder = holders.get(port)
    if holder:
        is_own = _is_own(context, holder)
        return None if is_own else _container_finding(context, port, name, holder)
    state = context.probe(port)
    if state == PORT_BUSY:
        return _process_finding(context, port, name)
    if state == PORT_DENIED and _is_below_unprivileged(context, port):
        message = f"podman sans root ne peut pas ouvrir le port {port} ({name})."
        fix = f"sudo sysctl net.ipv4.ip_unprivileged_port_start={port}"
        return Finding(Level.BLOCKING, message, fix)
    return None


def check_ports(context: DoctorContext) -> list[Finding]:
    holders = published_ports(context)
    checked = (
        _check_port(context, port, name, holders) for port, name in needed_ports(context).items()
    )
    problems = [finding for finding in checked if finding]
    return problems or [Finding(Level.OK, "Les ports de l'instance sont libres.")]
