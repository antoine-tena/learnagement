"""Registre des projets (`learnagement.toml`) et contrôle de leur périmètre API."""

import asyncio
import json
import os
import re
import tomllib
from pathlib import Path
from urllib.parse import urlparse

from pydantic import BaseModel, Field

PATH_CONVERTER = re.compile(r":\w+}")
# `app/api/core/projects.py` dans le dépôt ; dans le conteneur, `/app/core/projects.py`, sans
# dépôt autour : les fiches viennent alors de PROJECTS_MANIFEST.
REPO_DEPTH = 3
PROD_ENV = "prod"


class ProjectManifest(BaseModel):
    """Fiche `learnagement.toml` d'un projet."""

    name: str
    title: str
    roles: list[str]
    api: list[str] = Field(default_factory=list)
    port: int = 8000
    test: str = ""
    owner: str = ""
    # Nom du conteneur du projet sur son réseau ; vide hors d'une instance compose
    host: str = ""


async def is_call_from(client_host: str | None, project: ProjectManifest) -> bool:
    """Vrai si l'appel vient du conteneur du projet, seul avec l'API sur son réseau."""
    if not project.host:
        return True
    try:
        addresses = await asyncio.get_running_loop().getaddrinfo(project.host, None)
    except OSError:
        return False
    return client_host in {address[4][0] for address in addresses}


def normalize_route_path(path: str) -> str:
    """Retire les convertisseurs FastAPI (`:int`, `:str`, …) pour comparer à `openapi.json`."""
    return PATH_CONVERTER.sub("}", path).strip()


def _parse_api_entry(entry: str) -> tuple[str, str] | None:
    parts = entry.strip().split(None, 1)
    if len(parts) != 2:
        return None
    return parts[0].upper(), normalize_route_path(parts[1])


def allows_route(project: ProjectManifest, method: str, route_path: str) -> bool:
    """Vrai si la fiche du projet déclare cette méthode et cette route."""
    target = (method.upper(), normalize_route_path(route_path))
    return any(_parse_api_entry(entry) == target for entry in project.api)


def _scan_manifest_dirs() -> dict[str, ProjectManifest]:
    projects: dict[str, ProjectManifest] = {}
    parents = Path(__file__).resolve().parents
    if len(parents) <= REPO_DEPTH:
        return projects
    repo_root = parents[REPO_DEPTH]
    roots = [repo_root / "app" / "projects"]
    if os.getenv("ENV", "dev") != PROD_ENV:
        lab_root = repo_root / "lab"
        if lab_root.is_dir():
            roots.extend(lab_root.glob("*/*/projects"))

    for base in roots:
        if not base.is_dir():
            continue
        for manifest_path in sorted(base.glob("*/learnagement.toml")):
            data = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = ProjectManifest(**data)
            projects[manifest.name] = manifest
    return projects


def load_projects() -> dict[str, ProjectManifest]:
    """Charge les fiches depuis `PROJECTS_MANIFEST` (JSON) ou depuis le disque."""
    raw = os.getenv("PROJECTS_MANIFEST", "").strip()
    if raw:
        parsed = json.loads(raw)
        items = parsed.values() if isinstance(parsed, dict) else parsed
        return {item["name"]: ProjectManifest(**item) for item in items}
    return _scan_manifest_dirs()


def get_project(name: str) -> ProjectManifest | None:
    """Retourne la fiche d'un projet actif, ou `None`."""
    return load_projects().get(name)


def project_name_from_host(host: str) -> str:
    """Extrait le nom du projet depuis l'hôte (`mes-absences.localhost:443` -> `mes-absences`)."""
    hostname = host.split(":", 1)[0].strip().lower()
    if not hostname or "." not in hostname:
        return ""
    return hostname.split(".", 1)[0]


def is_project_origin(origin: str, projects: dict[str, ProjectManifest] | None = None) -> bool:
    """Vrai si l'en-tête `Origin` provient d'une page d'un projet."""
    parsed = urlparse(origin.strip())
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        return False
    catalog = projects if projects is not None else load_projects()
    candidate = project_name_from_host(hostname)
    return candidate in catalog
