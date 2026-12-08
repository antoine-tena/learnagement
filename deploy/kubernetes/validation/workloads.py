"""Services, sondes, contextes de sécurité et sondes du backend."""

from validation.constants import (
    EXPECTED_UIDS,
    HEALTH_PATH,
    PROBE_NAMES,
)
from validation.helpers import (
    Resource,
    matches_selector,
    pod_containers,
    require,
)


def _declares_port(containers: list[Resource], target: str | int) -> Resource | None:
    return next(
        (
            port
            for container in containers
            for port in container.get("ports", [])
            if port.get("name") == target or port.get("containerPort") == target
        ),
        None,
    )


def check_services(resources: list[Resource], workloads: list[Resource]) -> None:
    """Chaque Service vise une charge, et chaque port cible y est déclaré en TCP ou en UDP."""
    for service in (item for item in resources if item["kind"] == "Service"):
        name = service["metadata"]["name"]
        selector = service["spec"]["selector"]
        owner = next((item for item in workloads if matches_selector(item, selector)), None)
        require(owner is not None, f"{name}: no workload matches Service selector")
        for service_port in service["spec"]["ports"]:
            target = service_port["targetPort"]
            declared_port = _declares_port(pod_containers(owner), target)
            require(declared_port is not None, f"{name}: targetPort {target} is not declared")
            require(
                declared_port.get("protocol", "TCP") == service_port.get("protocol", "TCP"),
                f"{name}: Service/container protocol mismatch",
            )


def _check_probe_ports(container: Resource) -> None:
    for probe_name in PROBE_NAMES:
        probe = container.get(probe_name)
        if probe and "httpGet" in probe:
            port = probe["httpGet"]["port"]
            require(
                _declares_port([container], port) is not None,
                f"{container['name']} {probe_name}: unknown port {port}",
            )


def _check_security_context(container: Resource, expected_uid: int) -> None:
    name = container["name"]
    security = container.get("securityContext", {})
    require(security.get("runAsNonRoot") is True, f"{name}: runAsNonRoot missing")
    require(security.get("runAsUser") == expected_uid, f"{name}: unexpected runAsUser")
    require(security.get("runAsGroup") == expected_uid, f"{name}: unexpected runAsGroup")
    require(
        security.get("allowPrivilegeEscalation") is False,
        f"{name}: privilege escalation is not disabled",
    )
    require(
        "ALL" in security.get("capabilities", {}).get("drop", []),
        f"{name}: capabilities are not fully dropped",
    )


def check_workloads(workloads: list[Resource]) -> None:
    """Sondes HTTP sur un port déclaré, contextes de sécurité, profil seccomp."""
    for workload in workloads:
        pod_spec = workload["spec"]["template"]["spec"]
        for container in pod_spec["containers"]:
            _check_probe_ports(container)
            expected_uid = EXPECTED_UIDS.get(container["name"])
            if expected_uid is not None:
                _check_security_context(container, expected_uid)
        if workload["metadata"]["name"] in EXPECTED_UIDS:
            seccomp = pod_spec.get("securityContext", {}).get("seccompProfile", {})
            require(
                seccomp.get("type") == "RuntimeDefault",
                f"{workload['metadata']['name']}: RuntimeDefault seccomp missing",
            )


def check_backend(by_key: dict[tuple[str, str], Resource]) -> None:
    """La sonde de disponibilité du backend vise MySQL ; démarrage et vivacité visent /health."""
    backend = pod_containers(by_key[("Deployment", "backend")])[0]
    command = backend["readinessProbe"].get("exec", {}).get("command", [])
    require(
        bool(command) and command[0] == "python", "Backend readiness must use its Python TCP check"
    )
    require(
        "MYSQL_SERVER" in command[-1] and "MYSQL_PORT" in command[-1],
        "Backend readiness must use configured MySQL host and port",
    )
    require(
        backend["startupProbe"]["httpGet"]["path"] == HEALTH_PATH
        and backend["livenessProbe"]["httpGet"]["path"] == HEALTH_PATH,
        "Backend startup/liveness must continue to use /health",
    )


def check_network_config(by_key: dict[tuple[str, str], Resource]) -> None:
    """Les noms DNS et les ports internes de la ConfigMap suivent les Services."""
    network_config = by_key[("ConfigMap", "learnagement-network-config")]["data"]
    require(
        network_config.get("MYSQL_SERVER") == "mysql"
        and network_config.get("MYSQL_PORT") == "3306",
        "MySQL DNS/port do not match the Service contract",
    )
    require(
        network_config.get("BACKEND_PYTHON_DOCKER_URL") == "backend"
        and network_config.get("BACKEND_PYTHON_DOCKER_PORT") == "4000",
        "Backend DNS/port do not match the Service contract",
    )
