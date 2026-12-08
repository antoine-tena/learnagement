"""Valide statiquement la base Kubernetes rendue et les contrats de ses Containerfile.

Lancement depuis la racine du dépôt, après `uv sync --project deploy/kubernetes` :
`uv run --project deploy/kubernetes python deploy/kubernetes/validate_base.py`.
"""

import subprocess

import yaml

from validation.constants import BASE_DIR, RENDERED_RESOURCE_COUNT, ROOT
from validation.delivery import check_env_files_stay_out_of_images, check_workflow_is_manual
from validation.helpers import Resource, require
from validation.images import (
    check_applications,
    check_image_placeholders,
    check_nextjs_context,
)
from validation.policies import (
    check_backend_egress,
    check_ingress,
    check_policy_selectors,
)
from validation.references import check_external_references
from validation.workloads import (
    check_backend,
    check_network_config,
    check_services,
    check_workloads,
)


def render_base() -> list[Resource]:
    """Les ressources que `kubectl kustomize` produit pour la base."""
    rendered = subprocess.run(
        ["kubectl", "kustomize", BASE_DIR],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [item for item in yaml.safe_load_all(rendered.stdout) if item]


def main() -> None:
    resources = render_base()
    require(
        len(resources) == RENDERED_RESOURCE_COUNT,
        f"expected {RENDERED_RESOURCE_COUNT} rendered resources, got {len(resources)}",
    )
    by_key = {(item["kind"], item["metadata"]["name"]): item for item in resources}
    require(len(by_key) == len(resources), "duplicate resource kind/name")
    workloads = [item for item in resources if item["kind"] in {"Deployment", "StatefulSet"}]

    check_services(resources, workloads)
    check_workloads(workloads)
    check_backend(by_key)
    check_network_config(by_key)
    check_policy_selectors(resources, workloads)
    check_ingress(resources, by_key)
    check_backend_egress(by_key)
    check_external_references(resources, workloads)
    check_image_placeholders(by_key)
    require(
        not any(item["kind"] == "Secret" for item in resources), "secret data must remain external"
    )
    check_applications(by_key)
    check_nextjs_context()
    check_env_files_stay_out_of_images()
    check_workflow_is_manual()

    print(
        "PASS: 15 resources; Service selectors/ports, HTTP probes, Backend MySQL "
        "readiness, NetworkPolicy selectors, application security contexts, "
        "external Secrets, image placeholders, and rollout gates verified."
    )
    print("PASS: Backend egress allows only MySQL TCP/3306 and DNS TCP/UDP 53.")
    print("NOTE: PHP, Next.js and Dash egress remain open pending endpoint inventory.")


if __name__ == "__main__":
    main()
