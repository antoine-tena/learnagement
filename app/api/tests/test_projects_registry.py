"""Le registre des projets tel que le conteneur de l'API le charge."""

from pathlib import Path

import pytest

from core import projects

CONTAINER_MODULE_PATH = "/app/core/projects.py"


def test_registry_loads_from_the_shallow_container_layout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = Path(projects.__file__).read_text(encoding="utf-8")
    monkeypatch.delenv("PROJECTS_MANIFEST", raising=False)
    container_module: dict[str, object] = {
        "__name__": "container_projects",
        "__file__": CONTAINER_MODULE_PATH,
    }

    exec(compile(source, CONTAINER_MODULE_PATH, "exec"), container_module)

    assert container_module["load_projects"]() == {}  # type: ignore[operator]
