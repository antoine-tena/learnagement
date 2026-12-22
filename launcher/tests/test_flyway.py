"""Tests unitaires de l'orchestration Flyway et de la restauration (sans podman)."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from launcher import compose, db, flyway
from launcher.config import CONTAINERS
from launcher.tests.conftest import compose_variables


def _fake_query(
    *,
    tables: set[str] | None = None,
    columns: set[tuple[str, str]] | None = None,
    routines: set[str] | None = None,
    unfixed_module: bool = False,
) -> Callable[[str], list[list[str]]]:
    tables = tables or set()
    columns = columns or set()
    routines = routines or set()

    def query_rows(sql: str) -> list[list[str]]:
        if sql.startswith("SHOW TABLES"):
            return [[t] for t in sorted(tables)]
        if "information_schema.TABLES" in sql:
            return [["1"]] if any(f"'{t}'" in sql for t in tables) else []
        if "information_schema.COLUMNS" in sql:
            return [["1"]] if any(f"'{t}'" in sql and f"'{c}'" in sql for t, c in columns) else []
        if "information_schema.ROUTINES" in sql:
            return [["1"]] if any(f"'{r}'" in sql for r in routines) else []
        if "MAQUETTE_module" in sql and "front_DashPlotly" in sql:
            return [["1"]] if unfixed_module else []
        return []

    return query_rows


def test_detect_baseline_version_returns_none_when_history_exists() -> None:
    query = _fake_query(tables={"flyway_schema_history", "LNM_etudiant"})
    assert flyway.detect_baseline_version(query) is None


def test_detect_baseline_version_returns_none_on_empty_db() -> None:
    assert flyway.detect_baseline_version(_fake_query()) is None


@pytest.mark.parametrize(
    ("tables", "columns", "routines", "unfixed_module", "expected"),
    [
        ({"LNM_etudiant"}, {("LNM_etudiant", "anonymized_at")}, set(), False, "0.4.6"),
        ({"LNM_etudiant", "LNM_revoked_token"}, set(), set(), False, "0.4.5"),
        ({"LNM_etudiant"}, set(), {"assert_person_in_one_table"}, False, "0.4.3"),
        ({"LNM_etudiant", "LNM_responsabilite"}, set(), set(), True, "0.4.0"),
        ({"LNM_etudiant", "LNM_responsabilite"}, set(), set(), False, "0.4.1"),
        ({"LNM_etudiant", "LNM_calendar"}, set(), set(), False, "0.2.1"),
        ({"LNM_etudiant"}, set(), set(), False, "0.0.0"),
    ],
)
def test_detect_baseline_version_identifies_latest_applied(
    tables: set[str],
    columns: set[tuple[str, str]],
    routines: set[str],
    unfixed_module: bool,
    expected: str,
) -> None:
    query = _fake_query(
        tables=tables, columns=columns, routines=routines, unfixed_module=unfixed_module
    )
    assert flyway.detect_baseline_version(query) == expected


def test_apply_migrations_fresh_db_runs_migrate_only() -> None:
    calls: list[tuple[str, ...]] = []
    executed: list[str] = []

    was_empty = flyway.apply_migrations(
        _fake_query(),
        executed.append,
        runner=lambda *args: calls.append(args),
    )
    assert was_empty is True
    assert executed == []
    assert calls == [("migrate",)]


def test_apply_migrations_existing_db_baselines_and_drops_legacy_triggers() -> None:
    calls: list[tuple[str, ...]] = []
    executed: list[str] = []
    query = _fake_query(tables={"LNM_etudiant"}, columns={("LNM_etudiant", "anonymized_at")})

    was_empty = flyway.apply_migrations(
        query,
        executed.append,
        runner=lambda *args: calls.append(args),
    )
    assert was_empty is False
    assert len(executed) == 1
    for trigger in flyway.LEGACY_TRIGGERS:
        assert f"DROP TRIGGER IF EXISTS `{trigger}`;" in executed[0]
    assert calls == [("baseline", "-baselineVersion=0.4.6"), ("migrate",)]


def test_apply_migrations_aborts_on_flyway_failure() -> None:
    def failing_runner(*_args: str) -> None:
        raise subprocess.CalledProcessError(1, "flyway")

    with pytest.raises(subprocess.CalledProcessError):
        flyway.apply_migrations(_fake_query(), lambda _sql: None, runner=failing_runner)


def test_restore_executes_sql_files_including_flyway_history(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "0_struct_1.sql").write_text(
        "CREATE TABLE flyway_schema_history (v INT);", encoding="utf-8"
    )
    (tmp_path / "5_data_1.sql").write_text(
        "INSERT INTO flyway_schema_history VALUES (1);", encoding="utf-8"
    )
    (tmp_path / "99_trigger_1.sql").write_text("-- triggers", encoding="utf-8")
    ran: list[tuple[str, bool]] = []

    monkeypatch.setattr(
        db, "run_mysql", lambda sql, is_root=False: ran.append((sql, is_root)) or ""
    )
    db.restore(tmp_path)

    assert [item[0] for item in ran] == [
        "CREATE TABLE flyway_schema_history (v INT);",
        "INSERT INTO flyway_schema_history VALUES (1);",
        "-- triggers",
    ]
    assert all(is_root for _sql, is_root in ran)


@pytest.mark.parametrize("env_name", sorted(CONTAINERS))
def test_compose_places_flyway_with_digest_before_api(env_name: str) -> None:
    variables = compose_variables(ENV=env_name)
    services = yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))["services"]
    flyway_svc = services["flyway_test"]
    assert "@sha256:" in flyway_svc["image"]
    assert flyway_svc["depends_on"]["data_mysql_test"]["condition"] == "service_healthy"
    api_deps = services["backend_python_test"]["depends_on"]
    assert api_deps["flyway_test"]["condition"] == "service_completed_successfully"
