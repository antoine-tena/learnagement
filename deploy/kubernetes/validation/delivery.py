"""Ce qui ne doit jamais partir : aucun `.env` dans une image, aucune publication automatique."""

import yaml

from validation.constants import (
    APPLICATIONS,
    IMAGE_CONTEXT_ENV_PATTERNS,
    IMAGES_DIR,
    ROOT,
    WORKFLOW_FILE,
)
from validation.helpers import require


def check_env_files_stay_out_of_images() -> None:
    """Chaque `Containerfile.containerignore` exclut les `.env`, les clés et les certificats."""
    for application in APPLICATIONS:
        ignore_file = IMAGES_DIR / application / "Containerfile.containerignore"
        require(ignore_file.is_file(), f"{application}: Containerfile.containerignore is missing")
        lines = ignore_file.read_text(encoding="utf-8").splitlines()
        for pattern in IMAGE_CONTEXT_ENV_PATTERNS:
            require(pattern in lines, f"{application}: build context must exclude {pattern}")


def check_workflow_is_manual() -> None:
    """Le workflow des images ne se lance qu'à la main et ne publie rien."""
    workflow = yaml.safe_load((ROOT / WORKFLOW_FILE).read_text(encoding="utf-8"))
    # PyYAML lit la clé `on` comme le booléen True
    triggers = workflow.get(True, workflow.get("on"))
    require(
        set(triggers) == {"workflow_dispatch"},
        f"{WORKFLOW_FILE}: only workflow_dispatch may start the image workflow",
    )
    for job_name, job in workflow["jobs"].items():
        for step in job["steps"]:
            require(
                step.get("with", {}).get("push") is not True,
                f"{WORKFLOW_FILE} {job_name}: a step publishes an image",
            )
