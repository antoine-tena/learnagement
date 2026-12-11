"""Tests des kits de langages dans `lab/` et des outils OpenAPI/Schemathesis."""

import os
from pathlib import Path

from launcher import lab

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_all_repo_lab_frameworks_have_complete_kit() -> None:
    errors = lab.validate_lab_kits(REPO_ROOT)
    assert errors == [], f"Kits incomplets dans lab/ : {errors}"


def test_expected_kits_exist_and_nextjs_app_intact() -> None:
    expected = (
        "php/vanilla",
        "python/dash",
        "python/flask",
        "javascript/vanilla",
        "javascript/react",
        "javascript/nextjs",
        "java/spring-boot",
    )
    for model in expected:
        fw_dir = REPO_ROOT / "lab" / model
        assert fw_dir.is_dir(), f"{model} manquant"
        for entry in ("README.md", "lab.toml", "example", "template", "projects"):
            assert (fw_dir / entry).exists(), f"{model}/{entry} manquant"

    # Le front Next.js existant reste en place dans lab/javascript/nextjs/
    assert (REPO_ROOT / "lab" / "javascript" / "nextjs" / "package.json").is_file()
    assert (REPO_ROOT / "lab" / "javascript" / "nextjs" / "app").is_dir()


def test_validate_lab_kits_refuses_incomplete_folder(tmp_path: Path) -> None:
    incomplete = tmp_path / "lab" / "go" / "net-http"
    incomplete.mkdir(parents=True)
    errors = lab.validate_lab_kits(tmp_path)
    assert any("go/net-http" in err and "README.md" in err for err in errors)
    assert any("go/net-http" in err and "lab.toml" in err for err in errors)
    assert any("go/net-http" in err and "example/" in err for err in errors)
    assert any("go/net-http" in err and "template/" in err for err in errors)
    assert any("go/net-http" in err and "projects/" in err for err in errors)


def test_lab_new_works_for_all_new_kits(tmp_path: Path) -> None:
    for model in (
        "python/flask",
        "javascript/vanilla",
        "javascript/react",
        "javascript/nextjs",
        "java/spring-boot",
    ):
        src = REPO_ROOT / "lab" / model / "template"
        dst = tmp_path / "lab" / model / "template"
        dst.parent.mkdir(parents=True, exist_ok=True)
        import shutil

        shutil.copytree(src, dst)
        proj_name = f"proj-{model.replace('/', '-')}"
        created = lab.lab_new(model, proj_name, repo_root=tmp_path)
        assert (created / "learnagement.toml").is_file()
        assert (created / "Containerfile").is_file()


def test_lab_tools_and_gitignore() -> None:
    gen_script = REPO_ROOT / "lab" / "tools" / "generate_client.sh"
    contract_script = REPO_ROOT / "lab" / "tools" / "contract_test.sh"
    assert gen_script.is_file() and os.access(gen_script, os.X_OK)
    assert contract_script.is_file() and os.access(contract_script, os.X_OK)

    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "lab/generated/" in gitignore


def test_lab_readme_has_selection_table_and_archiving_rules() -> None:
    readme = (REPO_ROOT / "lab" / "README.md").read_text(encoding="utf-8")
    assert "Durée visée" in readme
    assert "Règles d'archivage" in readme
    for fw in (
        "python/flask",
        "javascript/vanilla",
        "javascript/react",
        "javascript/nextjs",
        "java/spring-boot",
    ):
        assert fw in readme
