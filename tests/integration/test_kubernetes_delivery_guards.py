"""Check, without kubectl, that no `.env` enters an image and that nothing publishes by itself."""

import sys
from pathlib import Path

import pytest
import yaml

KUBERNETES_DIR = Path(__file__).resolve().parents[2] / "deploy" / "kubernetes"
sys.path.insert(0, str(KUBERNETES_DIR))
try:
    from validation import delivery
    from validation.constants import APPLICATIONS
finally:
    sys.path.remove(str(KUBERNETES_DIR))


def test_every_image_context_excludes_env_files() -> None:
    delivery.check_env_files_stay_out_of_images()


def test_a_missing_exclusion_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for application in APPLICATIONS:
        folder = tmp_path / application
        folder.mkdir()
        (folder / "Containerfile.containerignore").write_text("**\n", encoding="utf-8")
    monkeypatch.setattr(delivery, "IMAGES_DIR", tmp_path)

    with pytest.raises(SystemExit, match="must exclude"):
        delivery.check_env_files_stay_out_of_images()


def test_the_image_workflow_starts_by_hand_only() -> None:
    delivery.check_workflow_is_manual()


def test_a_push_trigger_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    workflow = {"on": {"workflow_dispatch": None, "push": None}, "jobs": {}}
    (tmp_path / "workflow.yml").write_text(yaml.safe_dump(workflow), encoding="utf-8")
    monkeypatch.setattr(delivery, "ROOT", tmp_path)
    monkeypatch.setattr(delivery, "WORKFLOW_FILE", "workflow.yml")

    with pytest.raises(SystemExit, match="only workflow_dispatch"):
        delivery.check_workflow_is_manual()
