import subprocess
from pathlib import Path

import pytest
from check_docs import broken_links, duplicate_adr_numbers, main, slug

ROOT = Path(__file__).resolve().parents[2]


def repository(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    return root


@pytest.mark.parametrize(
    ("heading", "expected"),
    [
        ("Arrêt de l'app", "arrêt-de-lapp"),
        ("`start --env` : le détail", "start---env--le-détail"),
        ("[Un lien](a.md) puis 2.0", "un-lien-puis-20"),
    ],
)
def test_slug_is_the_anchor_of_github(heading: str, expected: str) -> None:
    assert slug(heading) == expected


def test_working_links_are_accepted(tmp_path: Path) -> None:
    page = (
        "# Titre\n## Titre\n[a](#titre) [b](#titre-1) [c](docs/b.md#là) [d](docs/) "
        "[e](https://example.org/x.md) [f](mailto:a@example.org)\n"
        "`[g](absent.md)`\n```\n[h](absent.md)\n```\n[ref]: /docs/b.md\n"
    )
    root = repository(tmp_path, {"README.md": page, "docs/b.md": "# Là\n[r](../README.md)\n"})
    assert broken_links(root) == []


def test_broken_file_anchor_and_reference_are_reported(tmp_path: Path) -> None:
    page = "[a](absent.md)\n![b](#nulle-part)\n[c]: docs/absent.md\n"
    root = repository(tmp_path, {"README.md": page, "docs/_archive/x.md": "[z](absent.md)\n"})
    assert broken_links(root) == [
        "README.md:1: absent.md (fichier absent)",
        "README.md:2: #nulle-part (ancre absente)",
        "README.md:3: docs/absent.md (fichier absent)",
    ]


def test_untracked_target_is_broken(tmp_path: Path) -> None:
    root = repository(tmp_path, {"README.md": "[a](local.md)\n"})
    (root / "local.md").write_text("", encoding="utf-8")
    assert broken_links(root) == ["README.md:1: local.md (fichier absent)"]


def test_duplicate_adr_number_fails(tmp_path: Path) -> None:
    root = repository(tmp_path, {"docs/adr/0001-a.md": "", "docs/adr/0001-b.md": ""})
    assert duplicate_adr_numbers(root) == ["docs/adr/: le numéro 0001 sert 2 fois"]
    assert main(root) == 1


def test_documentation_of_the_repository_holds() -> None:
    assert broken_links(ROOT) + duplicate_adr_numbers(ROOT) == []
