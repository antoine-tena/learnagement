"""L'import d'un instantané d'ADE : droits, écritures, second passage (learnagement#T-110)."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine

from app import app
from tests.access_matrix_fixtures import PROFILES
from tests.ade_helpers import (
    ADMIN,
    SESSIONS_URL,
    UNRECOGNIZED_URL,
    ade_database,
    ade_event,
    client_for,
    dump,
    patch_api,
    rows,
    snapshot,
)


@pytest.fixture()
def engine(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    with ade_database() as (database, connect):
        patch_api(monkeypatch, connect)
        yield database
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("profile", "status"), [("anonymous", 401), ("etudiant", 403), ("enseignant", 403)]
)
@pytest.mark.parametrize("method", ["POST", "GET"])
def test_only_staff_reaches_the_routes(profile: str, status: int, method: str) -> None:
    client = client_for(PROFILES[profile])
    url = SESSIONS_URL if method == "POST" else UNRECOGNIZED_URL
    body = snapshot(ade_event("a")) if method == "POST" else None
    assert client.request(method, url, json=body).status_code == status


def test_snapshot_gives_the_expected_sessions(engine: Engine) -> None:
    response = client_for(ADMIN).post(SESSIONS_URL, json=snapshot(ade_event("a")))

    assert response.status_code == 200, response.text
    assert response.json()["created"] == 1
    assert rows(
        engine,
        "SELECT ical_uid, date, end_date, id_module, id_seance_type, cancelled_at "
        "FROM EXT_seance_planned",
    ) == [("a", "2026-11-10 08:00:00", "2026-11-10 09:30:00", 1, 1, None)]
    assert rows(engine, "SELECT id_groupe FROM EXT_seance_planned_as_groupe") == [(10,)]
    assert rows(engine, "SELECT id_enseignant FROM EXT_seance_planned_as_enseignant") == [(20,)]


def test_second_pass_adds_and_changes_nothing(engine: Engine) -> None:
    client = client_for(ADMIN)
    payload = snapshot(ade_event("a"), ade_event("b", lines=("IDU-4-A1",)))
    client.post(SESSIONS_URL, json=payload)
    before = dump(engine)

    result = client.post(SESSIONS_URL, json=payload).json()

    assert (result["created"], result["updated"], result["unchanged"]) == (0, 0, 2)
    assert (result["moved"], result["cancelled"]) == (0, 0)
    assert dump(engine) == before


def test_new_export_stamp_is_not_a_change(engine: Engine) -> None:
    client = client_for(ADMIN)
    client.post(SESSIONS_URL, json=snapshot(ade_event("a")))
    later = snapshot(ade_event("a", exported="02/10/2026 04:00"), at="2026-10-02T02:00:00+00:00")

    assert client.post(SESSIONS_URL, json=later).json()["unchanged"] == 1


def test_unrecognized_part_is_counted_and_listed(engine: Engine) -> None:
    client = client_for(ADMIN)
    odd = ade_event("odd", summary="Réunion", lines=("INCONNU Dominique", "IDU-4-A1"))
    result = client.post(SESSIONS_URL, json=snapshot(ade_event("a"), odd)).json()

    report = client.get(UNRECOGNIZED_URL).json()

    assert result["unrecognized_sessions"] == 1
    assert (report["total_sessions"], report["unrecognized_sessions"]) == (2, 1)
    assert report["counts"] == {"module": 1, "session_type": 1, "teacher": 1, "group": 1}
    assert report["sessions"][0]["uid"] == "odd"
    assert {
        "element": "teacher",
        "raw_text": "INCONNU Dominique",
        "reason": "unknown_teacher",
    } in report["sessions"][0]["elements"]


@pytest.mark.parametrize(
    "payload",
    [
        snapshot(),
        snapshot(ade_event("a"), ade_event("a")),
        snapshot(ade_event("a"), ade_event("a ")),
        snapshot(ade_event("a", end="2026-11-10T08:00:00+00:00")),
        snapshot(ade_event("a", start="2026-11-10T08:00:00")),
        snapshot(ade_event("a"), {"uid": "b"}),
    ],
    ids=[
        "empty",
        "duplicate-uid",
        "duplicate-uid-padded",
        "no-duration",
        "no-time-zone",
        "partial-event",
    ],
)
def test_unreadable_snapshot_changes_nothing(engine: Engine, payload: dict[str, object]) -> None:
    client = client_for(ADMIN)
    client.post(SESSIONS_URL, json=snapshot(ade_event("kept")))
    before = dump(engine)

    assert client.post(SESSIONS_URL, json=payload).status_code == 422
    assert dump(engine) == before


def test_duplicate_uid_is_named_in_the_answer(engine: Engine) -> None:
    payload = snapshot(ade_event("a"), ade_event("a"))

    response = client_for(ADMIN).post(SESSIONS_URL, json=payload)

    assert response.status_code == 422
    assert "un identifiant iCal apparaît deux fois" in response.json()["detail"][0]["msg"]


def test_teacher_names_never_reach_the_logs(
    engine: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    client = client_for(ADMIN)
    event = ade_event("a", lines=("FICTIF CAMILLE", "INCONNU Dominique"))
    client.post(SESSIONS_URL, json=snapshot(event))
    client.get(UNRECOGNIZED_URL)

    captured = capsys.readouterr()
    logged = captured.out + captured.err
    assert "import_ade.completed" in logged
    assert "FICTIF" not in logged.upper()
    assert "DOMINIQUE" not in logged.upper()
