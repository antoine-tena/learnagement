"""Le .env de l'instance (mots de passe, clé JWT) n'entre jamais dans une image.

L'étape `prod` de chaque Containerfile copie le dossier de l'application (COPY .), que le web sert
tel quel : seuls `.containerignore` (podman) et `Containerfile.dockerignore` (docker) filtrent ce
que la copie prend.
"""

import re
from pathlib import Path

import pytest

from launcher.tests.conftest import ROOT

APP_DIRS = ["app/api", "app/assistant", "app/assistant/service", "app/dashboards", "app/web"]
IGNORE_FILES = (".containerignore", "Containerfile.dockerignore")
SECRET_PATHS = [
    ".env",
    ".env.local",
    ".env.prod",
    "container/.env",
    "sub/dir/.env",
    "deploy/.env",
    "key.pem",
]
KEPT_PATHS = ["container/entrypoint.sh", "composer.json", "app.py"]


def pattern_to_regex(pattern: str) -> re.Pattern[str]:
    """Un motif de .dockerignore : `*` dans un nom, `**/` pour n'importe quelle profondeur."""
    regex = ""
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            regex += "(?:.*/)?"
            index += 3
        elif pattern[index] == "*":
            regex += "[^/]*"
            index += 1
        elif pattern[index] == "?":
            regex += "[^/]"
            index += 1
        else:
            regex += re.escape(pattern[index])
            index += 1
    return re.compile(f"{regex}(?:/.*)?$")


def patterns_of(ignore_file: Path) -> list[re.Pattern[str]]:
    lines = ignore_file.read_text(encoding="utf-8").splitlines()
    return [pattern_to_regex(line) for line in lines if line.strip() and not line.startswith("#")]


def is_ignored(path: str, patterns: list[re.Pattern[str]]) -> bool:
    return any(pattern.match(path) for pattern in patterns)


@pytest.mark.parametrize("ignore_name", IGNORE_FILES)
@pytest.mark.parametrize("app_dir", APP_DIRS)
def test_the_env_never_enters_the_build_context(app_dir: str, ignore_name: str) -> None:
    patterns = patterns_of(ROOT / app_dir / ignore_name)
    for path in SECRET_PATHS:
        assert is_ignored(path, patterns), f"{app_dir}/{path} entrerait dans l'image"
    for path in KEPT_PATHS:
        assert not is_ignored(path, patterns), f"{app_dir}/{path} manquerait à l'image"


@pytest.mark.parametrize("app_dir", APP_DIRS)
def test_podman_and_docker_ignore_the_same_files(app_dir: str) -> None:
    contents = {(ROOT / app_dir / name).read_text(encoding="utf-8") for name in IGNORE_FILES}
    assert len(contents) == 1


@pytest.mark.parametrize("app_dir", APP_DIRS)
def test_the_prod_stage_copies_the_code_and_never_names_the_env(app_dir: str) -> None:
    containerfile = (ROOT / app_dir / "Containerfile").read_text(encoding="utf-8")
    stages = re.findall(r"^FROM .* AS (\w+)$", containerfile, re.MULTILINE)
    # web : les bibliothèques des pages se copient dans une étape à part, avant la base
    assert [stage for stage in stages if stage != "libraries"] == ["base", "dev", "prod"]
    prod_stage = containerfile.split("AS prod")[1]
    assert "COPY" in prod_stage and ". /" in prod_stage
    assert "COPY .env" not in containerfile
    assert ".env" not in re.sub(r"#.*", "", containerfile)


@pytest.mark.parametrize("app_dir", APP_DIRS)
def test_the_dev_stage_copies_no_code(app_dir: str) -> None:
    containerfile = (ROOT / app_dir / "Containerfile").read_text(encoding="utf-8")
    dev_stage = containerfile.split("AS dev")[1].split("AS prod")[0]
    assert "COPY" not in dev_stage


@pytest.mark.parametrize("app_dir", ["app/api", "app/assistant/service", "app/dashboards"])
def test_python_entrypoint_skips_sync_and_tests_in_prod(app_dir: str) -> None:
    """En production, uv sync et pytest ne tournent pas au démarrage ; exec passe les signaux."""
    entrypoint = (ROOT / app_dir / "container/entrypoint.sh").read_text(encoding="utf-8")
    assert 'if [ "$ENV" != "prod" ]' in entrypoint
    assert "exec python " in entrypoint
    # Rien après le bloc dev/prod ne lance uv sync ni pytest
    after_fi = entrypoint.split("\nfi\n", 1)[1]
    assert "uv sync" not in after_fi
    assert "pytest" not in after_fi
