"""Fiches `learnagement.toml` des projets : schéma, découverte et validations."""

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from launcher.config import PROD_ENV

ALLOWED_ROLES = frozenset({"etudiant", "enseignant", "administratif"})
ALLOWED_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE"})
PROJECT_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")

APP_PROJECTS_DIR = Path("app/projects")
LAB_DIR = Path("lab")
OPENAPI_PATH = Path("app/api/openapi.json")

IGNORED_DIRS = frozenset({".git", ".venv", "node_modules", "__pycache__", "vendor"})
SECRET_PATTERNS = (
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "clé privée"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "jeton GitHub"),
    (re.compile(r"\bsk_live_[A-Za-z0-9]{16,}\b"), "clé Stripe"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "clé AWS"),
    (
        re.compile(r"(?:JWT_SIGNING_KEY|INTERNAL_PROXY_SECRET|DB_PASSWORD)\s*=\s*['\"]?\S+"),
        "secret d'environnement en dur",
    ),
)


@dataclass(frozen=True)
class ProjectManifest:
    """Fiche `learnagement.toml` validée d'un projet."""

    name: str
    title: str
    roles: list[str]
    api: list[str]
    port: int
    test: str
    owner: str
    directory: Path

    def to_public_dict(self) -> dict[str, object]:
        """Représentation JSON transmise à l'API et au web."""
        return {
            "name": self.name,
            "title": self.title,
            "roles": self.roles,
            "api": self.api,
            "port": self.port,
            "test": self.test,
            "owner": self.owner,
        }


def validate_manifest_data(data: dict[str, object], project_dir: Path) -> ProjectManifest:
    """Valide les champs d'une fiche `learnagement.toml` et lève `ValueError` si invalide."""
    errors: list[str] = []

    name = data.get("name")
    if not isinstance(name, str) or not PROJECT_NAME_RE.match(name):
        errors.append(
            "Le champ `name` doit être un identifiant en minuscules (a-z, 0-9, tirets) "
            "dans `learnagement.toml`."
        )
    elif name != project_dir.name:
        errors.append(
            f"Le champ `name` ({name!r}) doit correspondre au nom du dossier "
            f"({project_dir.name!r}) dans `learnagement.toml`."
        )

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("Ajoutez un titre non vide dans le champ `title` de `learnagement.toml`.")

    roles = data.get("roles")
    if (
        not isinstance(roles, list)
        or not roles
        or not all(isinstance(role, str) and role in ALLOWED_ROLES for role in roles)
    ):
        allowed = ", ".join(sorted(ALLOWED_ROLES))
        errors.append(
            f"Renseignez `roles` avec au moins un rôle parmi ({allowed}) dans `learnagement.toml`."
        )

    api = data.get("api")
    if not isinstance(api, list) or not all(isinstance(entry, str) for entry in api):
        errors.append(
            "Le champ `api` doit être une liste de chaînes `MÉTHODE /route` "
            "dans `learnagement.toml`."
        )
    else:
        for entry in api:
            parts = entry.strip().split(None, 1)
            if (
                len(parts) != 2
                or parts[0].upper() not in ALLOWED_METHODS
                or not parts[1].startswith("/")
            ):
                errors.append(
                    f"L'entrée `api` {entry!r} doit avoir la forme `GET /route` "
                    "dans `learnagement.toml`."
                )

    port = data.get("port")
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        errors.append("Définissez un entier `port` entre 1 et 65535 dans `learnagement.toml`.")

    test_cmd = data.get("test")
    if not isinstance(test_cmd, str) or not test_cmd.strip():
        errors.append("Indiquez la commande de test dans le champ `test` de `learnagement.toml`.")

    owner = data.get("owner")
    if not isinstance(owner, str):
        errors.append("Définissez le champ `owner` (chaîne) dans `learnagement.toml`.")

    if errors:
        raise ValueError("\n".join(errors))

    return ProjectManifest(
        name=name,  # type: ignore[arg-type]
        title=title.strip(),  # type: ignore[union-attr]
        roles=list(roles),  # type: ignore[arg-type]
        api=[entry.strip() for entry in api],  # type: ignore[union-attr]
        port=port,  # type: ignore[arg-type]
        test=test_cmd.strip(),  # type: ignore[union-attr]
        owner=owner.strip(),  # type: ignore[union-attr]
        directory=project_dir,
    )


def load_manifest(project_dir: Path) -> ProjectManifest:
    """Lit et valide `project_dir / learnagement.toml`."""
    manifest_path = project_dir / "learnagement.toml"
    if not manifest_path.is_file():
        raise ValueError(
            f"Créez la fiche `{manifest_path}` avec les champs requis "
            "(name, title, roles, api, port, test, owner)."
        )
    try:
        data = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"Corrigez la syntaxe TOML de `{manifest_path}` : {error}.") from error
    return validate_manifest_data(data, project_dir)


def discover_projects(env: str, repo_root: Path = Path(".")) -> list[ProjectManifest]:
    """Liste les projets actifs : en prod, uniquement `app/projects/`, jamais `lab/`."""
    roots = [repo_root / APP_PROJECTS_DIR]
    if env != PROD_ENV:
        lab_root = repo_root / LAB_DIR
        if lab_root.is_dir():
            roots.extend(sorted(lab_root.glob("*/*/projects")))

    manifests: list[ProjectManifest] = []
    for base in roots:
        if not base.is_dir():
            continue
        for manifest_path in sorted(base.glob("*/learnagement.toml")):
            manifests.append(load_manifest(manifest_path.parent))
    return manifests


def find_project(name: str, repo_root: Path = Path(".")) -> tuple[Path, bool] | None:
    """Retourne `(dossier, est_dans_le_lab)` pour un projet nommé `name`, ou `None`."""
    app_candidate = repo_root / APP_PROJECTS_DIR / name
    if app_candidate.is_dir():
        return app_candidate, False
    lab_root = repo_root / LAB_DIR
    if lab_root.is_dir():
        for candidate in sorted(lab_root.glob(f"*/*/projects/{name}")):
            if candidate.is_dir():
                return candidate, True
    return None


def is_name_taken(name: str, repo_root: Path = Path(".")) -> bool:
    """Vrai si `name` est déjà pris dans `lab/` ou `app/`."""
    if (repo_root / "app" / name).exists() or (repo_root / APP_PROJECTS_DIR / name).exists():
        return True
    lab_root = repo_root / LAB_DIR
    return bool(lab_root.is_dir() and any(lab_root.glob(f"*/*/projects/{name}")))


def validate_api_routes(manifest: ProjectManifest, openapi_path: Path = OPENAPI_PATH) -> list[str]:
    """Vérifie que chaque route déclarée dans `api` existe dans `app/api/openapi.json`."""
    if not openapi_path.is_file():
        return [f"Exportez d'abord le contrat OpenAPI vers `{openapi_path}`."]
    spec = json.loads(openapi_path.read_text(encoding="utf-8"))
    paths: dict[str, dict[str, object]] = spec.get("paths", {})
    errors: list[str] = []
    for entry in manifest.api:
        method, route = entry.split(None, 1)
        methods = paths.get(route)
        if not isinstance(methods, dict) or method.lower() not in methods:
            errors.append(
                f"La route `{method.upper()} {route}` n'existe pas dans `{openapi_path}` : "
                "retirez-la de `learnagement.toml` ou faites-la approuver avant dans `app/api/`."
            )
    return errors


def scan_secrets(project_dir: Path) -> list[str]:
    """Détecte les fichiers `.env` ou secrets en dur dans le dossier du projet."""
    errors: list[str] = []
    for path in sorted(project_dir.rglob("*")):
        if any(part in IGNORED_DIRS for part in path.parts) or not path.is_file():
            continue
        if path.name == ".env" and path.read_text(encoding="utf-8", errors="ignore").strip():
            errors.append(
                f"Supprimez le fichier `{path}` qui contient des variables d'environnement locales."
            )
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(content):
                errors.append(
                    f"Retirez le {label} détecté dans `{path}` avant de partager le projet."
                )
    return errors
