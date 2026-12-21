"""Ouverte puis close : ce que la phase de saisie permet, et dans quelle transaction."""

from pathlib import Path

import pytest
from sqlalchemy import Engine, event

from tests import mobility_helpers

STUDENT_ID = 6  # un vœu (université 10, S8) non soumis
WISHES_URL = f"/university/etudiant/{STUDENT_ID}"
CLOSE_URL = "/university/admin/wishes/force-submit"
RESET_URL = f"/university/admin/mobility/reset-wishes/{STUDENT_ID}"
CAMPAIGN_SQL = "SELECT wishes_closed_by, wishes_closed_at IS NOT NULL FROM MOB_campaign"
STUDENT_WISHES_SQL = (
    "SELECT id_partner_university, priority, submission_date IS NOT NULL FROM MOB_wish "
    f"WHERE id_etudiant = {STUDENT_ID} ORDER BY priority"
)


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Engine:
    database = mobility_helpers.use_sqlite(monkeypatch, f"sqlite:///{tmp_path}/mobility.db")
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_SCHEMA)
    mobility_helpers.run_script(database, mobility_helpers.MOBILITY_DATASET)
    return database


def _record_transactions(engine: Engine) -> list[str]:
    """Journal des écritures et verrous : les requêtes sur la mobilité et les commits."""
    journal: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def _statement(_conn: object, _cursor: object, sql: str, *_args: object) -> None:
        words = sql.split()
        table = next((word for word in words if word.startswith("MOB_")), None)
        if table:
            journal.append(f"{words[0]} {table}")

    event.listen(engine, "commit", lambda _conn: journal.append("COMMIT"))
    return journal


def test_open_phase_accepts_every_student_write(
    monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    student = mobility_helpers.student_user(STUDENT_ID)
    client = mobility_helpers.client_as(monkeypatch, student)

    statuses = [
        client.post(f"{WISHES_URL}/wish/20").status_code,
        client.post(f"{WISHES_URL}/wish/30").status_code,
        client.post(f"{WISHES_URL}/wish/20/semestre/8/move/up").status_code,
        client.delete(f"{WISHES_URL}/wish/30/semestre/8").status_code,
        client.post(f"{WISHES_URL}/wishes/submit").status_code,
    ]

    assert statuses == [200, 200, 200, 200, 200]
    assert mobility_helpers.read_rows(engine, STUDENT_WISHES_SQL) == [(20, 1, 1), (10, 2, 1)]


def test_closing_records_who_and_submits_pending_wishes(
    monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)

    assert client.post(CLOSE_URL).status_code == 200

    assert mobility_helpers.read_rows(engine, CAMPAIGN_SQL) == [(900, 1)]
    assert mobility_helpers.read_rows(engine, STUDENT_WISHES_SQL) == [(10, 1, 1)]


def test_campaign_status_tells_the_phase_is_closed(
    monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    url = f"{WISHES_URL}/campaign-status"
    student = mobility_helpers.student_user(STUDENT_ID)
    assert mobility_helpers.client_as(monkeypatch, student).get(url).json() == {
        "is_open": True,
        "is_closed": False,
    }

    mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER).post(CLOSE_URL)

    assert mobility_helpers.client_as(monkeypatch, student).get(url).json() == {
        "is_open": False,
        "is_closed": True,
    }


def test_reset_of_one_student_is_refused_after_closing(
    monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)
    client.post(CLOSE_URL)

    response = client.post(RESET_URL)

    assert response.status_code == 409
    assert response.json() == {
        "detail": "La saisie des vœux est close : une soumission ne peut plus être annulée."
    }
    assert mobility_helpers.read_rows(engine, STUDENT_WISHES_SQL) == [(10, 1, 1)]


def test_new_campaign_launch_reopens_the_phase(
    monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    mobility_helpers.run_script(engine, "UPDATE MOB_campaign SET wishes_closed_at = '2026-11-30'")
    mobility_helpers.run_script(engine, "ALTER TABLE LNM_etudiant ADD mobility_note REAL")
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)

    assert client.post("/university/admin/campaign/launch", json={}).status_code == 200

    assert mobility_helpers.read_rows(engine, CAMPAIGN_SQL) == [(None, 0)]


@pytest.mark.parametrize(
    ("method", "suffix", "writes"),
    [
        ("POST", "wish/20", ["INSERT MOB_wish"]),
        ("DELETE", "wish/10/semestre/8", ["DELETE MOB_wish", "UPDATE MOB_wish"]),
        ("POST", "wishes/submit", ["UPDATE MOB_wish"]),
    ],
    ids=["add", "delete", "submit"],
)
def test_phase_is_locked_in_the_transaction_that_writes(
    monkeypatch: pytest.MonkeyPatch,
    engine: Engine,
    method: str,
    suffix: str,
    writes: list[str],
) -> None:
    student = mobility_helpers.student_user(STUDENT_ID)
    client = mobility_helpers.client_as(monkeypatch, student)
    journal = _record_transactions(engine)

    assert client.request(method, f"{WISHES_URL}/{suffix}").status_code == 200

    transaction = journal[: journal.index("COMMIT")]
    assert transaction[0] == "SELECT MOB_campaign"
    assert [step for step in transaction if not step.startswith("SELECT")] == writes


def test_closing_locks_the_campaign_before_submitting(
    monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    client = mobility_helpers.client_as(monkeypatch, mobility_helpers.RI_USER)
    journal = _record_transactions(engine)

    client.post(CLOSE_URL)

    assert journal == ["SELECT MOB_campaign", "UPDATE MOB_campaign", "UPDATE MOB_wish", "COMMIT"]
