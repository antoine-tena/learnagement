"""Deux processus sur la même base : même avancement, et un processus tué ne bloque personne."""

import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from domains.lnm_mobility_assignment import run_store
from tests import mobility_helpers, mobility_run_holder

API_DIR = Path(__file__).resolve().parents[1]
STATUS_URL = "/university/admin/assignment/status"
RUN_URL = "/university/admin/assignment/run"
# Les horodatages sont à la seconde : un lancement vivant a toujours moins de 2 s de retard.
STALE_SECONDS = 2
BEYOND_STALE_SECONDS = 3.5
INTERRUPTED_ERROR = "Le calcul a été interrompu, aucune affectation n'a été modifiée. Relancez-le."


@pytest.fixture
def database_url(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> str:
    url = f"sqlite:///{tmp_path}/mobility.db"
    database = mobility_helpers.use_sqlite(monkeypatch, url)
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_SCHEMA)
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_DATASET)
    monkeypatch.setattr(run_store, "ASSIGNMENT_RUN_STALE_SECONDS", STALE_SECONDS)
    return url


@pytest.fixture
def holder(database_url: str) -> Iterator[subprocess.Popen[str]]:
    """Un autre processus qui tient un lancement à l'étape 2."""
    command = [sys.executable, "-m", mobility_run_holder.__name__, database_url]
    process = subprocess.Popen(command, cwd=API_DIR, stdout=subprocess.PIPE, text=True)
    assert process.stdout is not None
    assert any(mobility_run_holder.HOLDER_READY_LINE in line for line in process.stdout)
    yield process
    process.kill()
    process.wait()


def _status(client: TestClient) -> tuple[object, ...]:
    status = client.get(STATUS_URL).json()
    return (status["state"], status["progress"], status["step"], status["error"])


def test_other_process_sees_the_run_until_its_owner_is_killed(
    monkeypatch: pytest.MonkeyPatch, holder: subprocess.Popen[str]
) -> None:
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)
    step = "Étape 2 : Tri des étudiants..."

    time.sleep(BEYOND_STALE_SECONDS)  # le battement tient le lancement en vie
    assert _status(client) == ("running", 30, step, None)
    assert client.post(RUN_URL, json={}).status_code == 409

    holder.kill()  # SIGKILL : rien n'est rendu ni nettoyé
    holder.wait()
    time.sleep(BEYOND_STALE_SECONDS)

    assert _status(client) == ("abandoned", 30, step, INTERRUPTED_ERROR)
    assert client.post(RUN_URL, json={"annee_scolaire": "2026-2027"}).status_code == 200
    assert client.get(STATUS_URL).json()["state"] == "succeeded"
