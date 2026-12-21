"""Commandes `lab new`, `lab run`, `lab check`, `lab promote` du lanceur."""

import shutil
import subprocess
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

import click

from launcher.docker import docker_command
from launcher.projects import (
    APP_PROJECTS_DIR,
    LAB_DIR,
    OPENAPI_PATH,
    PROJECT_NAME_RE,
    find_project,
    is_name_taken,
    load_manifest,
    scan_secrets,
    validate_api_routes,
)

COMMIT_SUBJECT_MAX_LENGTH = 50


class LabError(click.ClickException):
    """Erreur explicite d'une commande `lab`."""


def _run_cmd(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)


def lab_new(model: str, name: str, repo_root: Path = Path(".")) -> Path:
    """Copie un modèle du lab vers `lab/<modèle>/projects/<nom>`."""
    if not PROJECT_NAME_RE.match(name):
        raise LabError(
            f"Le nom `{name}` est invalide : utilisez uniquement des minuscules, "
            "chiffres et tirets."
        )
    template_dir = repo_root / LAB_DIR / model / "template"
    if not template_dir.is_dir():
        raise LabError(
            f"Le modèle `{model}` n'existe pas dans `lab/` (attendu : `{template_dir}`)."
        )
    if is_name_taken(name, repo_root):
        raise LabError(
            f"Le nom `{name}` est déjà pris dans `lab/` ou `app/` : choisissez un autre nom."
        )

    target_dir = repo_root / LAB_DIR / model / "projects" / name
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(template_dir, target_dir)

    manifest_path = target_dir / "learnagement.toml"
    if manifest_path.is_file():
        title = name.replace("-", " ").capitalize()
        content = manifest_path.read_text(encoding="utf-8")
        content = content.replace("{{name}}", name).replace("{{title}}", title)
        manifest_path.write_text(content, encoding="utf-8")
    return target_dir


def _check_container(
    project_dir: Path,
    name: str,
    port: int,
    test_cmd: str,
    engine_cmd: list[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    engine = engine_cmd or docker_command()
    image_tag = f"learnagement-check-{name}"

    build = _run_cmd([*engine, "build", "-t", image_tag, "."], project_dir)
    if build.returncode != 0:
        errors.append(
            f"La construction de l'image a échoué : corrigez `{project_dir / 'Containerfile'}` "
            f"({build.stderr.strip() or build.stdout.strip()})."
        )
        return errors

    tests = _run_cmd([*engine, "run", "--rm", image_tag, "sh", "-c", test_cmd], project_dir)
    if tests.returncode != 0:
        errors.append(
            f"Les tests du projet ont échoué (`{test_cmd}`) : corrigez-les avant de continuer."
        )

    container_name = f"learnagement-check-{name}-{int(time.time())}"
    started = _run_cmd(
        [
            *engine,
            "run",
            "-d",
            "--rm",
            "--name",
            container_name,
            "-p",
            f"127.0.0.1:0:{port}",
            image_tag,
        ],
        project_dir,
    )
    if started.returncode != 0:
        errors.append(
            "Le conteneur du projet n'a pas démarré : vérifiez son point d'entrée et le port "
            f"`{port}`."
        )
        return errors

    try:
        port_res = _run_cmd([*engine, "port", container_name, f"{port}/tcp"], project_dir)
        host_port = port_res.stdout.strip().splitlines()[0].rsplit(":", 1)[-1]
        url = f"http://127.0.0.1:{host_port}/"
        responded = False
        for _ in range(20):
            try:
                with urllib.request.urlopen(url, timeout=1) as resp:
                    if resp.status < 500:
                        responded = True
                        break
            except urllib.error.HTTPError as http_err:
                if http_err.code < 500:
                    responded = True
                    break
            except OSError:
                pass
            time.sleep(0.5)
        if not responded:
            errors.append(
                f"La page d'accueil sur le port `{port}` ne répond pas : vérifiez que le serveur "
                "écoute sur `0.0.0.0`."
            )
    finally:
        _run_cmd([*engine, "rm", "-f", container_name], project_dir)
        _run_cmd([*engine, "rmi", "-f", image_tag], project_dir)

    return errors


def lab_check(
    name: str,
    repo_root: Path = Path("."),
    run_container_checks: bool = True,
    engine_cmd: list[str] | None = None,
) -> list[str]:
    """Vérifie fiche, routes, secrets, image, tests et page d'accueil ; une phrase par manque."""
    found = find_project(name, repo_root)
    if found is None:
        return [
            f"Créez d'abord le projet `{name}` avec `lab new <modèle> {name}` "
            "(introuvable dans `lab/` et `app/projects/`)."
        ]
    project_dir, _ = found
    errors: list[str] = []

    manifest = None
    try:
        manifest = load_manifest(project_dir)
    except ValueError as err:
        errors.extend(line for line in str(err).splitlines() if line.strip())

    if manifest is not None:
        errors.extend(validate_api_routes(manifest, repo_root / OPENAPI_PATH))

    errors.extend(scan_secrets(project_dir))

    containerfile = project_dir / "Containerfile"
    if not containerfile.is_file():
        errors.append(f"Ajoutez un `{containerfile}` pour construire l'image du projet.")
    elif run_container_checks and manifest is not None:
        errors.extend(
            _check_container(project_dir, manifest.name, manifest.port, manifest.test, engine_cmd)
        )

    return errors


def _promotion_message(name: str) -> list[str]:
    """Un titre de 50 caractères au plus ; un nom trop long passe dans le corps."""
    subject = f"feat(projects): promote {name}"
    if len(subject) <= COMMIT_SUBJECT_MAX_LENGTH:
        return ["-m", subject]
    return ["-m", "feat(projects): promote a lab project", "-m", f"Projet : {name}."]


def lab_promote(
    name: str,
    repo_root: Path = Path("."),
    check_fn: Callable[[str, Path], list[str]] | None = None,
) -> str:
    """Promeut un projet du lab vers `app/projects/<nom>/` sur une nouvelle branche git."""
    found = find_project(name, repo_root)
    if found is None:
        raise LabError(f"Projet `{name}` introuvable dans `lab/`.")
    project_dir, is_lab = found
    if not is_lab:
        raise LabError(f"Le projet `{name}` est déjà dans `app/projects/`.")

    status = _run_cmd(["git", "status", "--porcelain"], repo_root)
    if status.returncode != 0 or status.stdout.strip():
        raise LabError(
            "Nettoyez votre copie de travail git (`git status` doit être vide) "
            "avant de promouvoir le projet."
        )

    manifest = load_manifest(project_dir)
    if not manifest.owner:
        raise LabError(
            "Renseignez le champ `owner` dans `learnagement.toml` avant de promouvoir le projet."
        )

    checker = check_fn or (lambda proj, root: lab_check(proj, repo_root=root))
    errors = checker(name, repo_root)
    if errors:
        raise LabError("\n".join(errors))

    branch = f"feat/project-{name}"
    checkout = _run_cmd(["git", "checkout", "-b", branch], repo_root)
    if checkout.returncode != 0:
        raise LabError(f"Impossible de créer la branche `{branch}` : {checkout.stderr.strip()}")

    dest_dir = repo_root / APP_PROJECTS_DIR / name
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    rel_src = project_dir.relative_to(repo_root)
    rel_dst = dest_dir.relative_to(repo_root)
    move = _run_cmd(["git", "mv", str(rel_src), str(rel_dst)], repo_root)
    if move.returncode != 0:
        raise LabError(f"Impossible de déplacer le projet : {move.stderr.strip()}")

    commit = _run_cmd(["git", "commit", *_promotion_message(name)], repo_root)
    if commit.returncode != 0:
        raise LabError(f"Impossible de créer le commit : {commit.stderr.strip()}")
    return branch


REQUIRED_KIT_FILES = ("README.md", "lab.toml")
REQUIRED_KIT_DIRS = ("example", "template", "projects")
REQUIRED_LAB_TOML_KEYS = ("level", "port", "run", "test")
NON_FRAMEWORK_LAB_DIRS = frozenset({"tools", "generated"})


def _validate_single_kit(fw_dir: Path, rel_name: str) -> list[str]:
    """Vérifie qu'un dossier `lab/<lang>/<framework>/` possède un kit complet."""
    errors: list[str] = []
    for filename in REQUIRED_KIT_FILES:
        if not (fw_dir / filename).is_file():
            errors.append(f"{rel_name} : fichier `{filename}` manquant.")
    for dirname in REQUIRED_KIT_DIRS:
        if not (fw_dir / dirname).is_dir():
            errors.append(f"{rel_name} : dossier `{dirname}/` manquant.")

    lab_toml = fw_dir / "lab.toml"
    if lab_toml.is_file():
        try:
            data = tomllib.loads(lab_toml.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as err:
            errors.append(f"{rel_name} : `lab.toml` invalide ({err}).")
        else:
            missing = [k for k in REQUIRED_LAB_TOML_KEYS if k not in data]
            if missing:
                keys = ", ".join(missing)
                errors.append(f"{rel_name} : clés manquantes dans `lab.toml` ({keys}).")

    example_dir = fw_dir / "example"
    if example_dir.is_dir() and not any(example_dir.iterdir()):
        errors.append(f"{rel_name} : le dossier `example/` est vide.")

    template_dir = fw_dir / "template"
    if template_dir.is_dir():
        for req in ("learnagement.toml", "Containerfile"):
            if not (template_dir / req).is_file():
                errors.append(f"{rel_name} : `template/{req}` manquant.")
    return errors


def validate_lab_kits(repo_root: Path = Path(".")) -> list[str]:
    """Refuse tout dossier `lab/<lang>/<framework>/` sans kit complet."""
    lab_root = repo_root / LAB_DIR
    if not lab_root.is_dir():
        return [f"Dossier `{LAB_DIR}` introuvable."]
    errors: list[str] = []
    for lang_dir in sorted(lab_root.iterdir()):
        if not lang_dir.is_dir() or lang_dir.name.startswith("."):
            continue
        if lang_dir.name in NON_FRAMEWORK_LAB_DIRS:
            continue
        for fw_dir in sorted(lang_dir.iterdir()):
            if not fw_dir.is_dir() or fw_dir.name.startswith("."):
                continue
            errors.extend(_validate_single_kit(fw_dir, f"{lang_dir.name}/{fw_dir.name}"))
    return errors
