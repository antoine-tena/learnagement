"""T-182 : chaque secret du manifeste est changé ici ou listé ; les clés restic pour de vrai."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from launcher.env_propagation import load_learnagement_manifest
from launcher.env_secrets import instance_secrets
from launcher.rotation.catalog import (
    JWT_KEY_ALIAS,
    ROTATED_EFFECTS,
    THIRD_PARTY_INSTRUCTIONS,
    rotated_names,
)
from launcher.rotation.restic import KEYS_SCRIPT_PATH


def test_no_secret_is_forgotten() -> None:
    known = set(ROTATED_EFFECTS) | set(THIRD_PARTY_INSTRUCTIONS)
    declared = load_learnagement_manifest().secret_names()
    assert declared - known == set()
    assert set(instance_secrets()) - known - {"SECRETS_ROTATED_AT"} == set()
    assert JWT_KEY_ALIAS in ROTATED_EFFECTS


@pytest.mark.parametrize(
    ("engine", "kept", "changed"),
    [
        ("mysql", "POSTGRES_PASSWORD", "MYSQL_ROOT_PASSWORD"),
        ("postgres", "MYSQL_ROOT_PASSWORD", "POSTGRES_PASSWORD"),
    ],
)
def test_the_unused_database_keeps_its_passwords(engine: str, kept: str, changed: str) -> None:
    values = {kept: "a-password", changed: "another-password", "JWT_SIGNING_KEY": ""}
    assert rotated_names(values, engine) == [changed]


@pytest.mark.skipif(not shutil.which("restic"), reason="restic absent de la machine")
def test_restic_keys_script_on_a_real_repository(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    variables = os.environ | {
        "BACKUP_REPOSITORY": str(repository),
        "RESTIC_CACHE_DIR": str(tmp_path / "cache"),
    }

    def keys(*action: str, old: str = "old-password", new: str = "new-password") -> str:
        script = KEYS_SCRIPT_PATH.read_text(encoding="utf-8")
        completed = subprocess.run(
            ["bash", "-c", script, "keys", *action],
            input=f"{old}\n{new}\n",
            env=variables,
            capture_output=True,
            text=True,
            check=True,
        )
        return completed.stdout

    def restic(password: str, *arguments: str) -> int:
        environment = variables | {"RESTIC_REPOSITORY": str(repository)}
        environment["RESTIC_PASSWORD"] = password
        return subprocess.run(
            ["restic", *arguments], env=environment, capture_output=True, check=False
        ).returncode

    keys("check")
    assert restic("old-password", "init") == 0
    keys("add")
    keys("add")
    keys("verify")
    assert restic("new-password", "snapshots") == 0
    assert restic("old-password", "snapshots") == 0
    listing = keys("current")
    assert listing.count('"current":true') == 1
    [current] = [key["id"] for key in json.loads(listing) if key["current"]]
    keys("remove", current)
    assert restic("new-password", "snapshots") != 0
    assert restic("old-password", "snapshots") == 0
    assert keys("current") == ""
    with pytest.raises(subprocess.CalledProcessError):
        keys("check", old="not-the-password")
