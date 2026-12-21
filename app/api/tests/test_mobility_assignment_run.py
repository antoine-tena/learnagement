"""Le lancement de l'affectation vit en base : un seul à la fois, lisible par tout processus."""

from pathlib import Path
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Connection, Engine

from api.dependencies import Rows
from domains.lnm_mobility_assignment import assignment_routes, run_store
from domains.lnm_mobility_assignment.schemas import AssignmentRunPayload
from models.user import User
from tests import mobility_helpers

RUN_URL = "/university/admin/assignment/run"
STATUS_URL = "/university/admin/assignment/status"
ASSIGNMENTS_SQL = "SELECT id_etudiant, status FROM MOB_assignment ORDER BY id_etudiant"
ASSIGNMENTS_BEFORE_RUN = [(5, "pending"), (8, "accepted")]
INTERNAL_ERROR = (
    "L'affectation a échoué, aucune affectation n'a été modifiée. "
    "Le détail est dans le journal de l'API."
)


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Engine:
    database = mobility_helpers.use_sqlite(monkeypatch, f"sqlite:///{tmp_path}/mobility.db")
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_SCHEMA)
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_DATASET)
    return database


@pytest.fixture
def ri_client(monkeypatch: pytest.MonkeyPatch, engine: Engine) -> TestClient:
    return mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)


def _open_run() -> int:
    payload = AssignmentRunPayload(annee_scolaire="2026-2027")
    return run_store.create_run(mobility_helpers.RI_USER, payload)


def _launch(client: TestClient) -> Response:
    return cast(Response, client.post(RUN_URL, json={"annee_scolaire": "2026-2027"}))


def _run_rows(engine: Engine) -> list[tuple[object, ...]]:
    return mobility_helpers.read_rows(
        engine,
        "SELECT state, running_lock, requested_by, error_code FROM MOB_assignment_run "
        "ORDER BY id_assignment_run",
    )


def test_status_before_any_run(ri_client: TestClient) -> None:
    status = ri_client.get(STATUS_URL).json()

    assert (status["is_running"], status["state"], status["progress"]) == (False, None, 0)


def test_finished_run_keeps_who_when_parameters_and_result(ri_client: TestClient) -> None:
    _launch(ri_client)

    status = ri_client.get(STATUS_URL).json()

    assert (status["state"], status["is_running"], status["progress"]) == ("succeeded", False, 100)
    assert (status["requested_by"], status["step"], status["error"]) == (900, "Terminé !", None)
    assert (status["eligible_count"], status["assigned_count"]) == (5, 4)
    assert status["parameters"]["annee_scolaire"] == "2026-2027"
    assert status["started_at"].endswith("Z")
    assert status["finished_at"].endswith("Z")


def test_second_launch_receives_409(engine: Engine, ri_client: TestClient) -> None:
    _open_run()

    response = _launch(ri_client)

    assert response.status_code == 409
    assert response.json() == {"detail": "Une affectation est déjà en cours."}
    assert _run_rows(engine) == [("running", 1, 900, None)]


def test_database_alone_refuses_a_second_running_run(
    monkeypatch: pytest.MonkeyPatch, engine: Engine, ri_client: TestClient
) -> None:
    _open_run()
    real_query = run_store._query
    seen: list[str] = []

    def blind_first_check(
        user: User,
        sql: str,
        params: dict[str, Any] | None = None,
        conn: Connection | None = None,
    ) -> Rows:
        # Comme deux lancements partis ensemble : aucun ne voit encore l'autre.
        is_first_check = "running_lock = 1" in sql and sql.lstrip().startswith("SELECT")
        if is_first_check and not seen:
            seen.append(sql)
            return []
        return real_query(user, sql, params, conn)

    monkeypatch.setattr(run_store, "_query", blind_first_check)

    assert _launch(ri_client).status_code == 409
    assert seen
    assert _run_rows(engine) == [("running", 1, 900, None)]


def test_failed_run_frees_the_lock_and_hides_the_trace(
    monkeypatch: pytest.MonkeyPatch, engine: Engine, ri_client: TestClient
) -> None:
    def fail_after_writes(*_args: object) -> None:
        raise RuntimeError("jean.dupont@example.org introuvable")

    # L'échec vient après la suppression et les insertions : tout doit être annulé.
    monkeypatch.setattr(run_store, "mark_succeeded", fail_after_writes)

    _launch(ri_client)
    response = ri_client.get(STATUS_URL)

    assert response.json()["state"] == "failed"
    assert response.json()["error"] == INTERNAL_ERROR
    assert "jean.dupont" not in response.text
    assert _run_rows(engine) == [("failed", None, 900, "internal")]
    assert mobility_helpers.read_rows(engine, ASSIGNMENTS_SQL) == ASSIGNMENTS_BEFORE_RUN


def test_abandoned_run_saves_nothing(engine: Engine) -> None:
    run_id = _open_run()
    mobility_helpers.run_script(
        engine, "UPDATE MOB_assignment_run SET state = 'abandoned', running_lock = NULL"
    )

    payload = AssignmentRunPayload(annee_scolaire="2026-2027")
    assignment_routes.execute_assignment_task(run_id, payload, mobility_helpers.RI_USER)

    assert mobility_helpers.read_rows(engine, ASSIGNMENTS_SQL) == ASSIGNMENTS_BEFORE_RUN
    assert _run_rows(engine) == [("abandoned", None, 900, None)]


@pytest.mark.parametrize("main_role", ["etudiant", "enseignant", "administratif"])
def test_status_and_launch_refused_without_ri_role(
    monkeypatch: pytest.MonkeyPatch, engine: Engine, main_role: str
) -> None:
    user = mobility_helpers.student_user(1).model_copy(
        update={"main_role": main_role, "roles": ["connected_user", main_role]}
    )
    client = mobility_helpers.client_as(monkeypatch, user)

    assert client.get(STATUS_URL).status_code == 403
    assert _launch(client).status_code == 403
    assert _run_rows(engine) == []
