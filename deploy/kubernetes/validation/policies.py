"""Les NetworkPolicy : sélecteurs, ports servis, entrées de MySQL et du backend, sorties du backend."""

from validation.constants import (
    BACKEND_PORT,
    DNS_PORT,
    FRONTENDS,
    MYSQL_PORT,
    NAME_LABEL,
)
from validation.helpers import (
    Resource,
    matches_selector,
    pod_containers,
    policy_allows,
    require,
    source_names,
)


def _served_ports(workloads: list[Resource]) -> set[str | int]:
    return {
        port.get("name", port["containerPort"])
        for workload in workloads
        for container in pod_containers(workload)
        for port in container.get("ports", [])
    } | {
        port["containerPort"]
        for workload in workloads
        for container in pod_containers(workload)
        for port in container.get("ports", [])
    }


def _check_policy_rules(
    policy: Resource, selected: list[Resource], workloads: list[Resource]
) -> None:
    name = policy["metadata"]["name"]
    served = _served_ports(selected)
    for rule in policy["spec"].get("ingress", []):
        for allowed_port in rule.get("ports", []):
            port = allowed_port["port"]
            require(
                port in served, f"{name}: ingress port {port} is not served by selected workload"
            )
        for source in rule.get("from", []):
            source_selector = source.get("podSelector", {}).get("matchLabels")
            if source_selector is not None:
                require(
                    any(matches_selector(workload, source_selector) for workload in workloads),
                    f"{name}: ingress source matches no workload",
                )


def check_policy_selectors(resources: list[Resource], workloads: list[Resource]) -> None:
    """Chaque politique vise une charge, n'ouvre que des ports servis et ne nomme que des pods existants."""
    for policy in (item for item in resources if item["kind"] == "NetworkPolicy"):
        selector = policy["spec"]["podSelector"]["matchLabels"]
        selected = [workload for workload in workloads if matches_selector(workload, selector)]
        require(bool(selected), f"{policy['metadata']['name']}: selector matches no workload")
        _check_policy_rules(policy, selected, workloads)


def _restricts_egress_of(frontend: str, resources: list[Resource]) -> bool:
    return any(
        frontend in policy["spec"].get("podSelector", {}).get("matchLabels", {}).get(NAME_LABEL, "")
        for policy in resources
        if policy["kind"] == "NetworkPolicy" and "Egress" in policy["spec"].get("policyTypes", [])
    )


def check_ingress(resources: list[Resource], by_key: dict[tuple[str, str], Resource]) -> None:
    """MySQL n'accepte que le backend ; le backend n'accepte que les interfaces ; leurs sorties restent libres."""
    mysql_ingress = by_key.get(("NetworkPolicy", "mysql-ingress"))
    backend_ingress = by_key.get(("NetworkPolicy", "backend-ingress"))
    require(mysql_ingress is not None, "MySQL ingress policy is missing")
    require(backend_ingress is not None, "Backend ingress policy is missing")
    require(
        policy_allows(mysql_ingress, "backend", "TCP", MYSQL_PORT),
        "MySQL ingress must allow Backend TCP/3306",
    )
    for frontend in FRONTENDS:
        require(
            policy_allows(backend_ingress, frontend, "TCP", BACKEND_PORT),
            f"Backend ingress must allow {frontend} TCP/4000",
        )
        require(
            not _restricts_egress_of(frontend, resources),
            f"{frontend} egress must not be restricted before external endpoints are confirmed",
        )


def _is_mysql_rule(rule: Resource) -> bool:
    return (
        bool(rule.get("to"))
        and all(name == "mysql" for name in source_names(rule, "to"))
        and all(
            port.get("protocol") == "TCP" and port.get("port") == MYSQL_PORT
            for port in rule.get("ports", [])
        )
    )


def _is_dns_rule(rule: Resource) -> bool:
    return (
        not rule.get("to")
        and bool(rule.get("ports"))
        and all(
            port.get("protocol") in {"TCP", "UDP"} and port.get("port") == DNS_PORT
            for port in rule["ports"]
        )
    )


def check_backend_egress(by_key: dict[tuple[str, str], Resource]) -> None:
    """La sortie du backend ne va que vers MySQL en TCP/3306 et vers le DNS en TCP et UDP."""
    egress = by_key.get(("NetworkPolicy", "backend-egress"))
    require(egress is not None, "Backend egress policy is missing")
    require(
        egress["spec"].get("policyTypes") == ["Egress"],
        "Backend egress policy must isolate only egress",
    )
    rules = egress["spec"].get("egress", [])
    mysql_rules = [rule for rule in rules if "mysql" in source_names(rule, "to")]
    require(
        any(
            any(
                port.get("protocol") == "TCP" and port.get("port") == MYSQL_PORT
                for port in rule.get("ports", [])
            )
            for rule in mysql_rules
        ),
        "Backend egress must allow TCP/3306 to MySQL",
    )
    dns_ports = {
        (port.get("protocol"), port.get("port"))
        for rule in rules
        if not rule.get("to")
        for port in rule.get("ports", [])
    }
    require(
        {("UDP", DNS_PORT), ("TCP", DNS_PORT)} <= dns_ports, "Backend egress must allow UDP/TCP DNS"
    )
    require(
        all(_is_mysql_rule(rule) or _is_dns_rule(rule) for rule in rules),
        "Backend egress contains a destination or port outside MySQL/DNS",
    )
