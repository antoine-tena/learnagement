"""Dependabot couvre chaque fichier de verrouillage et chaque Containerfile suivis par git.

`.github/dependabot.yml` est généré par ion-repo : il se corrige là-bas. `PENDING_IN_ION_REPO` liste
ce qui y manque encore (learnagement#T-179) ; un dossier nouveau, absent des deux, fait échouer.
"""

from pathlib import Path, PurePosixPath

import yaml
from check_docs import tracked_files

ROOT = Path(__file__).resolve().parents[2]
ECOSYSTEM_BY_FILE = {
    "uv.lock": "uv",
    "pnpm-lock.yaml": "npm",
    "package-lock.json": "npm",
    "yarn.lock": "npm",
    "composer.lock": "composer",
    "Cargo.lock": "cargo",
    "Containerfile": "docker",
}
PENDING_IN_ION_REPO = {
    "cargo": ["/app/importers"],
    "composer": ["/app/web"],
    "docker": [
        "/app/api",
        "/app/assistant",
        "/app/assistant/service",
        "/app/dashboards",
        "/app/importers",
        "/app/web",
        "/deploy/backup",
        "/deploy/kubernetes/images/backend",
        "/deploy/kubernetes/images/front-dash",
        "/deploy/kubernetes/images/front-nextjs",
        "/deploy/kubernetes/images/front-php",
        "/lab/java/spring-boot/template",
        "/lab/javascript/nextjs",
        "/lab/javascript/nextjs/template",
        "/lab/javascript/react/template",
        "/lab/javascript/vanilla/template",
        "/lab/php/vanilla/template",
        "/lab/python/dash/template",
        "/lab/python/flask/template",
    ],
    "npm": ["/app/web"],
    "uv": [
        "/",
        "/app/assistant",
        "/app/assistant/service",
        "/app/dashboards",
        "/app/importers",
        "/deploy/kubernetes",
        "/packages/env_manifest",
        "/tests/e2e",
        "/tests/integration",
    ],
}


def needed(files: list[str]) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for name in files:
        path = PurePosixPath(name)
        if path.name in ECOSYSTEM_BY_FILE:
            folder = "/" if str(path.parent) == "." else f"/{path.parent}"
            found.add((ECOSYSTEM_BY_FILE[path.name], folder))
    return found


def declared(config: str) -> set[tuple[str, str]]:
    return {
        (update["package-ecosystem"], folder)
        for update in yaml.safe_load(config)["updates"]
        for folder in update.get("directories", [update.get("directory")])
    }


def missing_from_dependabot() -> set[tuple[str, str]]:
    config = (ROOT / ".github/dependabot.yml").read_text(encoding="utf-8")
    return needed(tracked_files(ROOT)) - declared(config)


PENDING = {(name, folder) for name, folders in PENDING_IN_ION_REPO.items() for folder in folders}


def test_every_new_lockfile_or_containerfile_is_declared() -> None:
    assert sorted(missing_from_dependabot() - PENDING) == []


def test_pending_list_only_holds_what_is_still_missing() -> None:
    assert sorted(PENDING - missing_from_dependabot()) == []


def test_undeclared_lockfile_is_needed() -> None:
    config = "updates:\n  - package-ecosystem: uv\n    directories: ['/a']\n"
    files = ["a/uv.lock", "b/uv.lock", "Cargo.lock", "a/pyproject.toml"]
    assert needed(files) - declared(config) == {("uv", "/b"), ("cargo", "/")}
