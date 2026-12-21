"""`lab check` : les commandes passées au moteur de conteneurs, et les tests d'un modèle."""

import shutil
import subprocess
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from launcher import lab

REPO_ROOT = Path(__file__).resolve().parents[2]
# Un moteur factice qui refuse ce que podman refuse : un contexte de build absent du dossier
# courant, un port d'hôte nul. `port` répond l'adresse passée en premier argument.
FAKE_ENGINE = """
import pathlib, sys

served_port, args = sys.argv[1], sys.argv[2:]
if args[0] == "build" and not pathlib.Path(args[-1]).is_dir():
    sys.exit(f"Error: context must be a directory: {args[-1]}")
if "-p" in args and args[args.index("-p") + 1].split(":")[1] == "0":
    sys.exit("Error: parsing host port: port numbers must be between 1 and 65535, got 0")
if args[0] == "port":
    print(f"127.0.0.1:{served_port}")
"""


class _HomePage(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def home_page_port() -> Iterator[int]:
    server = HTTPServer(("127.0.0.1", 0), _HomePage)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()


def test_check_is_green_on_a_new_project_from_the_repo_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, home_page_port: int
) -> None:
    template = Path("lab/php/vanilla/template")
    shutil.copytree(REPO_ROOT / template, tmp_path / template)
    (tmp_path / "app" / "api").mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "app/api/openapi.json", tmp_path / "app/api/openapi.json")
    engine = tmp_path / "engine.py"
    engine.write_text(FAKE_ENGINE, encoding="utf-8")
    monkeypatch.chdir(tmp_path)  # la CLI appelle `lab check` avec des chemins relatifs
    lab.lab_new("php/vanilla", "mes-absences")

    errors = lab.lab_check(
        "mes-absences", engine_cmd=[sys.executable, str(engine), str(home_page_port)]
    )

    assert errors == []


def test_dash_template_tests_import_the_app(tmp_path: Path) -> None:
    project = tmp_path / "essai"
    shutil.copytree(REPO_ROOT / "lab/python/dash/template", project)
    (project / "app.py").write_text("GREETING = 'bonjour'\n", encoding="utf-8")
    (project / "tests/test_app.py").write_text(
        "from app import GREETING\n\n\ndef test_greeting() -> None:\n    assert GREETING\n",
        encoding="utf-8",
    )
    pytest_script = shutil.which("pytest")  # comme `uv run pytest` : sans le dossier courant
    assert pytest_script

    done = subprocess.run(
        [pytest_script, "-q", "-p", "no:cacheprovider"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )

    assert done.returncode == 0, done.stdout
