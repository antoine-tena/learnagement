"""Les Secrets et ConfigMap que les charges lisent sans les définir."""

from validation.constants import EXTERNAL_REFERENCES
from validation.helpers import Resource, pod_containers, require

KIND_BY_ENV_SOURCE = {"secretKeyRef": "Secret", "configMapKeyRef": "ConfigMap"}
KIND_BY_ENV_FROM = {"secretRef": "Secret", "configMapRef": "ConfigMap"}


def _container_references(container: Resource) -> set[tuple[str, str]]:
    references: set[tuple[str, str]] = set()
    for variable in container.get("env", []):
        for source_kind, kind in KIND_BY_ENV_SOURCE.items():
            source = variable.get("valueFrom", {}).get(source_kind)
            if source:
                references.add((kind, source["name"]))
    for source_kind, kind in KIND_BY_ENV_FROM.items():
        source = container.get("envFrom", [{}])[0].get(source_kind)
        if source:
            references.add((kind, source["name"]))
    return references


def check_external_references(resources: list[Resource], workloads: list[Resource]) -> None:
    """Les références hors de la base sont exactement les prérequis documentés."""
    references: set[tuple[str, str]] = set()
    for workload in workloads:
        for container in pod_containers(workload):
            references |= _container_references(container)
        for volume in workload["spec"]["template"]["spec"].get("volumes", []):
            if "secret" in volume:
                references.add(("Secret", volume["secret"]["secretName"]))
    local_objects = {(item["kind"], item["metadata"]["name"]) for item in resources}
    require(
        references - local_objects == EXTERNAL_REFERENCES,
        "external Secret/ConfigMap references differ from the documented runtime prerequisites",
    )
