"""Droit d'accès et d'effacement d'un enseignant sur les séances prévues (learnagement#T-110)."""

import json
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest
from click.testing import CliRunner

from launcher import cli as cli_module
from launcher import db_client, teacher_data

# 20 : la personne qui demande ; 22 : son homonyme exact ; 23 : le même nom de famille ;
# 21 : une autre collègue.
SCHEMA = """
CREATE TABLE LNM_enseignant (id_enseignant INTEGER PRIMARY KEY, nom TEXT, prenom TEXT);
CREATE TABLE EXT_seance_planned (
    id_seance_planned INTEGER PRIMARY KEY, ical_uid TEXT, date TEXT, end_date TEXT,
    summary TEXT, cancelled_at TEXT
);
CREATE TABLE EXT_seance_planned_as_enseignant (id_seance_planned INTEGER, id_enseignant INTEGER);
CREATE TABLE EXT_seance_planned_erased_enseignant (
    id_seance_planned INTEGER, id_enseignant INTEGER
);
CREATE TABLE EXT_seance_planned_unrecognized (
    id_seance_planned INTEGER, line_number INTEGER, element TEXT, raw_text TEXT, reason TEXT
);
INSERT INTO LNM_enseignant VALUES
    (20, 'Fictif', 'Camille'), (21, 'Imaginé', 'Léa'),
    (22, 'Fictif', 'Camille'), (23, 'Fictif', 'Sam');
INSERT INTO EXT_seance_planned
    (id_seance_planned, ical_uid, date, end_date, summary, cancelled_at)
VALUES
    (1, 'a', '2026-11-10 08:00:00', '2026-11-10 09:30:00', 'INFO732 (CM)', NULL),
    (2, 'b', '2026-11-11 08:00:00', '2026-11-11 09:30:00', 'INFO732 (TD)', NULL),
    (3, 'c', '2026-11-12 08:00:00', '2026-11-12 09:30:00', 'INFO732 (TP)', NULL),
    (4, 'd', '2026-11-13 08:00:00', '2026-11-13 09:30:00', 'MATH501 (CM)', NULL);
INSERT INTO EXT_seance_planned_as_enseignant VALUES (1, 20), (1, 21), (2, 23), (3, 22);
INSERT INTO EXT_seance_planned_unrecognized VALUES
    (2, 0, 'teacher', 'Camille Fictif (provisoire)', 'unknown_teacher'),
    (2, 1, 'teacher', 'IMAGINÉ Léa remplaçante', 'unknown_teacher'),
    (4, 0, 'teacher', 'FICTIF CAMILLE', 'ambiguous_teacher'),
    (4, 1, 'line', 'FICTIF SAM salle 2', 'unrecognized_line');
"""


@pytest.fixture()
def database(monkeypatch: pytest.MonkeyPatch) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.executescript(SCHEMA)

    def query_rows(sql: str) -> list[list[str]]:
        return [["NULL" if v is None else str(v) for v in row] for row in conn.execute(sql)]

    def execute_sql(sql: str) -> None:
        conn.executescript(sql.replace("START TRANSACTION;", "BEGIN;"))

    monkeypatch.setattr(db_client, "query_rows", query_rows)
    monkeypatch.setattr(db_client, "execute_sql", execute_sql)
    yield conn
    conn.close()


def _rows(conn: sqlite3.Connection, table: str) -> list[tuple[object, ...]]:
    return list(conn.execute(f"SELECT * FROM {table} ORDER BY 1, 2"))


@pytest.mark.parametrize(
    ("last_name", "first_name", "line", "is_named"),
    [
        ("Œillet", "Camille", "OEILLET CAMILLE", True),
        ("Imaginé", "Léa", "Mme Lea IMAGINE (provisoire)", True),
        ("Fictif", "Jean-Pierre", "FICTIF Jean Pierre", True),
        ("Fictif", "Camille", "FICTIF SAM", False),
        ("Fictif", "Camille", "FICTIF", False),
        ("Fictif", "Sam", "FICTIF Samuel", False),
    ],
)
def test_a_line_names_a_teacher_by_both_names(
    last_name: str, first_name: str, line: str, is_named: bool
) -> None:
    teacher = teacher_data.Teacher(1, last_name, first_name)
    assert teacher.is_named_in(line) is is_named


def test_export_holds_the_sessions_and_lines_of_that_teacher_only(
    database: sqlite3.Connection,
) -> None:
    payload = teacher_data.export_teacher_data(20)

    assert payload["teacher"] == {"id_enseignant": 20, "nom": "Fictif", "prenom": "Camille"}
    assert payload["planned_sessions"] == [
        {
            "uid": "a",
            "start": "2026-11-10T08:00:00Z",
            "end": "2026-11-10T09:30:00Z",
            "cancelled_at": None,
            "summary": "INFO732 (CM)",
        }
    ]
    assert [line["raw_text"] for line in payload["unrecognized_lines"]] == [
        "Camille Fictif (provisoire)",
        "FICTIF CAMILLE",
    ]
    assert payload["erased_session_uids"] == []


def test_erasure_leaves_the_namesakes_and_colleagues_untouched(
    database: sqlite3.Connection,
) -> None:
    teachers_before = _rows(database, "LNM_enseignant")

    teacher_data.erase_teacher_data(teacher_data.plan_erasure(20))

    assert _rows(database, "EXT_seance_planned_as_enseignant") == [(1, 21), (2, 23), (3, 22)]
    assert [row[3] for row in _rows(database, "EXT_seance_planned_unrecognized")] == [
        "IMAGINÉ Léa remplaçante",
        "FICTIF SAM salle 2",
    ]
    erased = _rows(database, "EXT_seance_planned_erased_enseignant")
    assert erased == [(1, 20), (2, 20), (4, 20)]
    assert _rows(database, "LNM_enseignant") == teachers_before
    assert teacher_data.plan_erasure(20).session_ids == []
    assert teacher_data.export_teacher_data(20)["erased_session_uids"] == ["a", "b", "d"]


def test_an_unknown_teacher_is_refused(database: sqlite3.Connection) -> None:
    with pytest.raises(LookupError, match="introuvable"):
        teacher_data.plan_erasure(999)


def test_erase_command_writes_nothing_without_confirmation(
    database: sqlite3.Connection,
) -> None:
    before = _rows(database, "EXT_seance_planned_as_enseignant")

    refused = CliRunner().invoke(cli_module.cli, ["erase-teacher-data", "20"], input="n\n")

    assert refused.exit_code != 0
    assert "1 lien(s) de séance et 2 ligne(s)" in refused.output
    assert "Une séance publiée ensuite" in refused.output
    assert _rows(database, "EXT_seance_planned_as_enseignant") == before
    assert _rows(database, "EXT_seance_planned_erased_enseignant") == []


def test_erase_and_export_commands(database: sqlite3.Connection, tmp_path: Path) -> None:
    runner = CliRunner()

    erased = runner.invoke(cli_module.cli, ["erase-teacher-data", "20"], input="y\n")
    again = runner.invoke(cli_module.cli, ["erase-teacher-data", "20"])
    out_file = tmp_path / "export.json"
    exported = runner.invoke(
        cli_module.cli, ["export-teacher-data", "20", "--output", str(out_file)]
    )

    assert erased.exit_code == 0, erased.output
    assert "Rien à effacer" in again.output
    assert exported.exit_code == 0, exported.output
    assert json.loads(out_file.read_text(encoding="utf-8"))["planned_sessions"] == []
