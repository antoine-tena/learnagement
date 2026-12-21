"""Deux dépôts temporaires, sans réseau : celui de l'enseignant et le fork qui a tout déplacé."""

import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from student_branches import main

USERS_CODE = "".join(f"def user_{number}():\n    return {number}\n\n" for number in range(10))


Report = Callable[..., str]


class Sandbox:
    def __init__(self, root: Path) -> None:
        self.upstream = root / "upstream"
        self.fork = root / "fork"

    def git(self, repository: Path, *arguments: str) -> str:
        completed = subprocess.run(
            ["git", *arguments], cwd=repository, capture_output=True, text=True, check=True
        )
        return completed.stdout.strip()

    def commit(self, repository: Path, message: str, files: dict[str, str]) -> str:
        for name, content in files.items():
            path = repository / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, "utf-8")
        self.git(repository, "add", "--", *files)
        self.git(repository, "commit", "-q", "-m", message)
        return self.git(repository, "rev-parse", "HEAD")

    def student_commit(self, branch: str, files: dict[str, str]) -> str:
        """Un commit sur une branche d'upstream, créée depuis `dev` au besoin."""
        exists = self.git(self.upstream, "branch", "--list", branch)
        self.git(self.upstream, "switch", "-q", *([] if exists else ["-c"]), branch)
        sha = self.commit(self.upstream, f"travail sur {branch}", files)
        self.git(self.upstream, "switch", "-q", "dev")
        return sha

    def move(self, moves: dict[str, str]) -> None:
        for old, new in moves.items():
            (self.fork / new).parent.mkdir(parents=True, exist_ok=True)
            self.git(self.fork, "mv", old, new)
        self.git(self.fork, "commit", "-q", "-m", "déplacer les dossiers")


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Sandbox:
    for variable in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(variable)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Camille")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "camille@example.org")
    boxes = Sandbox(tmp_path)
    boxes.upstream.mkdir()
    boxes.git(boxes.upstream, "init", "-q", "-b", "dev")
    files = {
        "backend/users.py": USERS_CODE,
        "db/sql/V0.1.0__start.sql": "CREATE TABLE a (b INT);\n",
    }
    boxes.commit(boxes.upstream, "départ", files)
    boxes.git(tmp_path, "clone", "-q", "-o", "upstream", str(boxes.upstream), str(boxes.fork))
    boxes.git(boxes.fork, "switch", "-q", "-c", "develop")
    boxes.move(
        {
            "backend/users.py": "app/api/users.py",
            "db/sql/V0.1.0__start.sql": "database/migrations/V0.1.0__start.sql",
        }
    )
    (boxes.fork / ".github").mkdir()
    monkeypatch.chdir(boxes.fork)
    return boxes


@pytest.fixture
def report(capsys: pytest.CaptureFixture[str]) -> Report:
    """Lance la commande dans le fork et rend ce qu'elle affiche."""

    def run(*arguments: str) -> str:
        assert main(["--base", "develop", *arguments]) == 0, capsys.readouterr().err
        return capsys.readouterr().out

    return run
