"""`lab check` : les commandes passées au moteur de conteneurs."""

import shutil
import sys
from pathlib import Path

import pytest

from launcher import lab

REPO_ROOT = Path(__file__).resolve().parents[2]
# Un moteur factice qui refuse, comme podman, un contexte de build absent du dossier courant.
FAKE_ENGINE = """
import pathlib, sys

args = sys.argv[1:]
if args[0] == "build" and not pathlib.Path(args[-1]).is_dir():
    sys.exit(f"Error: context must be a directory: {args[-1]}")
if args[0] == "run" and "-d" in args:
    sys.exit("container refused by the fake engine")
"""


def test_check_builds_the_project_when_called_from_the_repo_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    template = Path("lab/php/vanilla/template")
    shutil.copytree(REPO_ROOT / template, tmp_path / template)
    (tmp_path / "app" / "api").mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "app/api/openapi.json", tmp_path / "app/api/openapi.json")
    engine = tmp_path / "engine.py"
    engine.write_text(FAKE_ENGINE, encoding="utf-8")
    monkeypatch.chdir(tmp_path)  # la CLI appelle `lab check` avec des chemins relatifs
    lab.lab_new("php/vanilla", "mes-absences")

    errors = lab.lab_check("mes-absences", engine_cmd=[sys.executable, str(engine)])

    assert not [error for error in errors if "construction de l'image" in error], errors
