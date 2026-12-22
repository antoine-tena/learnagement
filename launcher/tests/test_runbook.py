"""Ce que le carnet d'exploitation nomme existe : conteneurs, services, variables, sauvegarde."""

import re
from pathlib import Path

import pytest

from launcher.config import COMPOSE_FRAGMENTS, CONTAINERS, PROD_ENV
from launcher.env import load_env_file

ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = (ROOT / "docs/runbook.md").read_text(encoding="utf-8")
PROD_FRAGMENTS = "\n".join(
    (ROOT / COMPOSE_FRAGMENTS[container]).read_text(encoding="utf-8")
    for container in CONTAINERS[PROD_ENV]
)
BACKUP_SCRIPT = (ROOT / "deploy/backup/backup.sh").read_text(encoding="utf-8")
VARIABLE_PATTERN = re.compile(r"`([A-Z][A-Z0-9]*_[A-Z0-9_]+)(\*)?(?:=[a-z]+)?`")


def _cited(pattern: str) -> list[str]:
    found = sorted(set(re.findall(pattern, RUNBOOK)))
    assert found, f"le carnet ne cite plus rien pour {pattern}"
    return found


def _looped_containers() -> list[str]:
    """Les noms de la boucle qui garde les journaux."""
    names = re.search(r"for name in ([a-z_ ]+); do", RUNBOOK)
    assert names is not None
    return names[1].split()


@pytest.mark.parametrize("name", [*_cited(r"learnagement_([a-z_]+)_prod\b"), *_looped_containers()])
def test_cited_container_runs_in_production(name: str) -> None:
    assert f"container_name: learnagement_{name}_${{INSTANCE_NAME}}" in PROD_FRAGMENTS


def test_cited_compose_services_exist() -> None:
    for services in _cited(r"compose\.yaml up -d ([a-z_ ]+)"):
        for service in services.split():
            name = service.removesuffix(f"_{PROD_ENV}")
            assert re.search(rf"^ +{name}_\$\{{INSTANCE_NAME}}:$", PROD_FRAGMENTS, re.MULTILINE)


@pytest.mark.parametrize("command", _cited(r"backup\.sh ([a-z-]+)"))
def test_cited_backup_command_exists(command: str) -> None:
    assert re.search(rf"^    {command}\) ", BACKUP_SCRIPT, re.MULTILINE)


def test_cited_variables_are_in_the_skeleton() -> None:
    known = load_env_file(ROOT / "deploy/env.skeleton")
    cited = VARIABLE_PATTERN.findall(RUNBOOK)
    assert cited
    for name, is_prefix in cited:
        assert any(key.startswith(name) if is_prefix else key == name for key in known), name
