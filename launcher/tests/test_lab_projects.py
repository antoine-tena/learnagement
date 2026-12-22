"""Tests des fiches `learnagement.toml`, des commandes `lab` et du compose isolé."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from launcher import compose, lab
from launcher.config import CONTAINERS
from launcher.projects import ProjectManifest, discover_projects, load_manifest
from launcher.tests.conftest import compose_variables

REPO_ROOT = Path(__file__).resolve().parents[2]


def _copy_templates(tmp_path: Path) -> None:
    for model in ("php/vanilla", "python/dash"):
        src = REPO_ROOT / "lab" / model / "template"
        dst = tmp_path / "lab" / model / "template"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst)
    openapi_dst = tmp_path / "app" / "api" / "openapi.json"
    openapi_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_ROOT / "app" / "api" / "openapi.json", openapi_dst)


def test_lab_new_copies_template_and_refuses_duplicate(tmp_path: Path) -> None:
    _copy_templates(tmp_path)
    created = lab.lab_new("php/vanilla", "mes-absences", repo_root=tmp_path)
    assert (created / "learnagement.toml").is_file()
    manifest = load_manifest(created)
    assert manifest.name == "mes-absences"
    assert manifest.api == ["GET /etudiants/{id_etudiant}/absences"]

    with pytest.raises(lab.LabError, match="déjà pris"):
        lab.lab_new("python/dash", "mes-absences", repo_root=tmp_path)

    (tmp_path / "app" / "projects" / "deja-la").mkdir(parents=True)
    with pytest.raises(lab.LabError, match="déjà pris"):
        lab.lab_new("php/vanilla", "deja-la", repo_root=tmp_path)


def test_lab_check_reports_one_sentence_per_issue(tmp_path: Path) -> None:
    _copy_templates(tmp_path)
    project_dir = lab.lab_new("php/vanilla", "mon-test", repo_root=tmp_path)
    (project_dir / "learnagement.toml").write_text(
        'name = "mon-test"\ntitle = "Mon test"\nroles = ["etudiant"]\n'
        'api = ["GET /route/inexistante"]\nport = 8000\ntest = "php tests/run.php"\nowner = ""\n',
        encoding="utf-8",
    )
    (project_dir / "secret.txt").write_text("ghp_1234567890123456789012345", encoding="utf-8")
    (project_dir / "Containerfile").unlink()

    errors = lab.lab_check("mon-test", repo_root=tmp_path, run_container_checks=False)
    assert len(errors) == 3
    assert any("n'existe pas" in err for err in errors)
    assert any("jeton GitHub" in err for err in errors)
    assert any("Containerfile" in err for err in errors)


def test_lab_promote_moves_project_and_commits_on_new_branch(tmp_path: Path) -> None:
    _copy_templates(tmp_path)
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.org"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )

    project_dir = lab.lab_new("python/dash", "mes-absences", repo_root=tmp_path)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=tmp_path, check=True, capture_output=True)

    # Refuse si owner est vide
    with pytest.raises(lab.LabError, match="owner"):
        lab.lab_promote(
            "mes-absences",
            repo_root=tmp_path,
            check_fn=lambda _n, _r: [],
        )

    # Renseigne owner mais arbre sale -> refuse
    toml_path = project_dir / "learnagement.toml"
    toml_path.write_text(
        toml_path.read_text(encoding="utf-8").replace('owner = ""', 'owner = "antoine"'),
        encoding="utf-8",
    )
    with pytest.raises(lab.LabError, match="git status"):
        lab.lab_promote("mes-absences", repo_root=tmp_path, check_fn=lambda _n, _r: [])

    # Commit propre puis promotion
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "set owner"], cwd=tmp_path, check=True, capture_output=True
    )
    branch = lab.lab_promote(
        "mes-absences",
        repo_root=tmp_path,
        check_fn=lambda _n, _r: [],
    )
    assert branch == "feat/project-mes-absences"
    assert not project_dir.exists()
    log = subprocess.run(
        ["git", "log", "-1", "--format=%s%n%b"], cwd=tmp_path, check=True, capture_output=True
    ).stdout.decode()
    subject, _, body = log.partition("\n")
    assert len(subject) <= 50
    assert "mes-absences" in subject + body
    assert "T-65" not in log
    assert (tmp_path / "app" / "projects" / "mes-absences" / "learnagement.toml").is_file()


def test_prod_discovers_only_app_projects_never_lab(tmp_path: Path) -> None:
    _copy_templates(tmp_path)
    lab.lab_new("php/vanilla", "projet-lab", repo_root=tmp_path)
    app_proj = tmp_path / "app" / "projects" / "projet-prod"
    shutil.copytree(tmp_path / "lab" / "php" / "vanilla" / "template", app_proj)
    (app_proj / "learnagement.toml").write_text(
        'name = "projet-prod"\ntitle = "Projet Prod"\nroles = ["etudiant"]\n'
        'api = ["GET /etudiants/{id_etudiant}/absences"]\nport = 8000\n'
        'test = "php tests/run.php"\nowner = "antoine"\n',
        encoding="utf-8",
    )

    dev_names = {p.name for p in discover_projects("dev", repo_root=tmp_path)}
    prod_names = {p.name for p in discover_projects("prod", repo_root=tmp_path)}
    assert dev_names == {"projet-lab", "projet-prod"}
    assert prod_names == {"projet-prod"}


def test_compose_isolates_project_network_and_wires_forward_auth() -> None:
    project = ProjectManifest(
        name="mes-absences",
        title="Mes absences",
        roles=["etudiant"],
        api=["GET /etudiants/{id_etudiant}/absences"],
        port=8000,
        test="php tests/run.php",
        owner="antoine",
        directory=Path("app/projects/mes-absences"),
    )
    variables = compose_variables(
        ENV="prod",
        INSTANCE_PROTOCOL="https",
        FRONT_PHP_PROTOCOL="https",
        TRAEFIK_MODE="local",
        BACKEND_PYTHON_DOCKER_PORT="4000",
    )
    rendered = compose.render_compose(CONTAINERS["prod"], variables, projects=[project])
    parsed = yaml.safe_load(rendered)

    proj_service = parsed["services"]["project_mes_absences_test"]
    assert proj_service["networks"] == ["learnagement_project_mes-absences_test"]
    net = parsed["networks"]["learnagement_project_mes-absences_test"]
    assert net["internal"] is True

    # L'API et Traefik joignent ce réseau, jamais la base ni les autres fronts
    net_name = "learnagement_project_mes-absences_test"
    assert net_name in parsed["services"]["backend_python_test"]["networks"]
    assert net_name in parsed["services"]["reverse_proxy_traefik_test"]["networks"]
    assert net_name not in parsed["services"]["data_mysql_test"]["networks"]

    labels = proj_service["labels"]
    assert any("forwardauth.authResponseHeaders=X-Project-Token" in lbl for lbl in labels)
    auth_addr = "forwardauth.address=https://backend_python_test:4000/projects/auth"
    assert any(auth_addr in lbl for lbl in labels)

    # PROJECTS_MANIFEST transmis à l'API et au web
    web_env = parsed["services"]["front_php_test"]["environment"]
    manifest_entry = next(e for e in web_env if e.startswith("PROJECTS_MANIFEST="))
    loaded = json.loads(manifest_entry.split("=", 1)[1])
    assert loaded[0]["name"] == "mes-absences"


def _rendered_project(protocol: str) -> dict[str, object]:
    project = ProjectManifest(
        name="mes-absences",
        title="Mes absences",
        roles=["etudiant"],
        api=["GET /etudiants/{id_etudiant}/absences"],
        port=8000,
        test="php tests/run.php",
        owner="antoine",
        directory=Path("app/projects/mes-absences"),
    )
    variables = compose_variables(
        ENV="prod",
        INSTANCE_PROTOCOL=protocol,
        FRONT_PHP_PROTOCOL=protocol,
        TRAEFIK_MODE="local",
        BACKEND_PYTHON_DOCKER_PORT="4000",
    )
    rendered = compose.render_compose(CONTAINERS["prod"], variables, projects=[project])
    return yaml.safe_load(rendered)


def test_project_gets_the_internal_certificate_but_never_its_key() -> None:
    service = _rendered_project("https")["services"]["project_mes_absences_test"]

    assert [volume.split(":")[0].rsplit("/", 1)[-1] for volume in service["volumes"]] == [
        "cert.pem"
    ]
    assert (
        "traefik.http.middlewares.project_auth_test.forwardauth.tls.insecureSkipVerify=true"
        in (service["labels"])
    )


def test_project_of_a_plain_http_instance_mounts_nothing() -> None:
    service = _rendered_project("http")["services"]["project_mes_absences_test"]

    assert "volumes" not in service
    assert not [label for label in service["labels"] if "forwardauth.tls" in label]


def test_api_knows_the_container_of_each_project_and_hides_its_cookie() -> None:
    services = _rendered_project("http")["services"]
    container = services["project_mes_absences_test"]["container_name"]
    api_env = services["backend_python_test"]["environment"]
    manifest_entry = next(e for e in api_env if e.startswith("PROJECTS_MANIFEST="))

    assert json.loads(manifest_entry.split("=", 1)[1])[0]["host"] == container
    assert (
        "traefik.http.middlewares.project_auth_test.forwardauth.authResponseHeaders="
        "X-Project-Token,Cookie"
    ) in services["project_mes_absences_test"]["labels"]
