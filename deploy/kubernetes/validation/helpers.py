"""Les petites fonctions que partagent les contrôles."""

from typing import Any

from validation.constants import NAME_LABEL

Resource = dict[str, Any]


def require(is_satisfied: bool, message: str) -> None:
    """Arrête le contrôle avec `FAIL: message` quand la condition n'est pas tenue."""
    if not is_satisfied:
        raise SystemExit(f"FAIL: {message}")


def pod_labels(workload: Resource) -> dict[str, str]:
    return workload["spec"]["template"]["metadata"]["labels"]


def pod_containers(workload: Resource) -> list[Resource]:
    return workload["spec"]["template"]["spec"]["containers"]


def matches_selector(workload: Resource, selector: dict[str, str]) -> bool:
    """Vrai si les étiquettes du pod portent toutes celles du sélecteur."""
    labels = pod_labels(workload)
    return all(labels.get(key) == value for key, value in selector.items())


def source_names(rule: Resource, direction: str = "from") -> list[str | None]:
    """Le nom d'application de chaque pod nommé par une règle réseau."""
    return [
        peer.get("podSelector", {}).get("matchLabels", {}).get(NAME_LABEL)
        for peer in rule.get(direction, [])
    ]


def policy_allows(policy: Resource, source_name: str, protocol: str, port: int) -> bool:
    """Vrai si une règle d'entrée accepte `source_name` sur ce protocole et ce port."""
    return any(
        source_name in source_names(rule)
        and any(
            allowed.get("protocol") == protocol and allowed.get("port") == port
            for allowed in rule.get("ports", [])
        )
        for rule in policy["spec"].get("ingress", [])
    )
