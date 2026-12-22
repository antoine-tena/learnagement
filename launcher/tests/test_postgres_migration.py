"""Tests unitaires de la migration PostgreSQL 17 (learnagement#T-39)."""

from __future__ import annotations

import importlib.util
import re
import sys
from decimal import Decimal
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import pytest
import yaml

from launcher import compose, db, db_client, db_postgres, flyway, secondary_keys
from launcher.config import CONTAINERS
from launcher.tests.conftest import compose_variables

REPO_ROOT = Path(__file__).resolve().parents[2]
PG_MIGRATIONS_DIR = REPO_ROOT / "database" / "migrations-postgres"
PGLOADER_CONFIG = REPO_ROOT / "database" / "tools" / "mysql_to_postgres.load"
VERIFY_SCRIPT = REPO_ROOT / "database" / "tools" / "verify_pg_migration.py"


def _load_verify_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("verify_pg_migration", VERIFY_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["verify_pg_migration"] = module
    spec.loader.exec_module(module)
    return module


def test_postgres_migrations_are_valid_and_mysql_free() -> None:
    schema_sql = (PG_MIGRATIONS_DIR / "V0.4.6__schema_init_postgres.sql").read_text(
        encoding="utf-8"
    )
    person_sql = (PG_MIGRATIONS_DIR / "V0.4.7__person_in_one_table_postgres.sql").read_text(
        encoding="utf-8"
    )
    step2_sql = (PG_MIGRATIONS_DIR / "V0.5.0__migration_step_2_postgre.sql").read_text(
        encoding="utf-8"
    )
    trigger_sql = (PG_MIGRATIONS_DIR / "R__trigger_init.sql").read_text(encoding="utf-8")

    for forbidden in ("AUTO_INCREMENT", "ENGINE=InnoDB", "DELIMITER", "`", "TINYINT", "DATETIME"):
        assert forbidden not in schema_sql
        assert forbidden not in person_sql
        assert forbidden not in step2_sql
        assert forbidden not in trigger_sql

    tables = re.findall(r"CREATE TABLE\s+(\w+)", schema_sql)
    assert len(tables) == 54
    assert "LNM_etudiant" in tables
    assert "LNM_seance_type" in tables
    assert "MRDBF_system_request" not in tables

    secondary_names = re.findall(r"CONSTRAINT\s+(secondary_\w+)\s+UNIQUE", schema_sql)
    assert len(secondary_names) == len(set(secondary_names))
    assert len(secondary_names) >= 40

    assert "assert_person_in_one_table" in person_sql
    assert "USING ERRCODE = '45000'" in person_sql
    assert person_sql.count("CREATE TRIGGER ") == 6

    assert 'RENAME COLUMN "intitulé" TO intitule' in step2_sql
    assert "RENAME TO MOB_filiere_quota" in step2_sql
    assert "RENAME COLUMN id_quota TO id_filiere_quota" in step2_sql
    assert "RENAME TO MOB_wish" in step2_sql

    assert trigger_sql.count("DROP TRIGGER IF EXISTS ") == 4
    assert trigger_sql.count("CREATE TRIGGER ") == 4


def test_postgres_triggers_backfill_every_missing_row_as_mysql_does() -> None:
    triggers = (PG_MIGRATIONS_DIR / "R__trigger_init.sql").read_text(encoding="utf-8")

    # MySQL complète toutes les séquences (39 au plus) et toutes les séances manquantes.
    assert "generate_series(1, LEAST(s.nombre, 39))" in triggers
    assert "WHERE ms.id_module_sequence = NEW.id_module_sequence" not in triggers
    assert triggers.count("WHERE NOT EXISTS (") == 2


@pytest.mark.parametrize("table", ["lnm_administratif", "lnm_enseignant", "lnm_etudiant"])
def test_postgres_refuses_two_accounts_differing_only_by_case(table: str) -> None:
    schema = (PG_MIGRATIONS_DIR / "V0.4.6__schema_init_postgres.sql").read_text(encoding="utf-8")

    for column in ("login", "mail"):
        index = f"CREATE UNIQUE INDEX idx_{table}_lower_{column} ON {table} (LOWER({column}));"
        assert index.lower() in schema.lower()


def test_pgloader_config_has_safe_options_and_no_secrets() -> None:
    content = PGLOADER_CONFIG.read_text(encoding="utf-8")
    assert "${MYSQL_MIGRATION_URL}" in content
    assert "${POSTGRES_MIGRATION_URL}" in content
    assert "data only" in content
    assert "disable triggers" in content
    assert "reset sequences" in content
    assert "flyway_schema_history" in content
    assert "ExplicitSecondaryKs_" in content


def test_pgloader_config_is_readable_by_pgloader() -> None:
    """Les trois formes que pgloader 3.6 refuse ou interprète mal, relevées sur une copie."""
    commands = "\n".join(
        line
        for line in PGLOADER_CONFIG.read_text(encoding="utf-8").splitlines()
        if not line.startswith("--")
    )
    cast_targets = re.findall(r"^\s*type .+? to (.+?)(?= drop| using|,$)", commands, re.MULTILINE)
    assert cast_targets == ["smallint", "smallint", "integer", "real", "float8", "timestamp"]
    assert re.search(r"~/[^/]*/[a-z]", commands) is None
    assert "ALTER SCHEMA 'learnagement' RENAME TO 'public'" in commands


def test_pgloader_config_renames_every_mixed_case_column_around_the_load() -> None:
    """pgloader met les noms en minuscules : sans ce renommage, le chargement échoue."""
    schema = (PG_MIGRATIONS_DIR / "V0.4.6__schema_init_postgres.sql").read_text(encoding="utf-8")
    mixed_case = set(re.findall(r'^\s+"(\w*[A-Z]\w*)" ', schema, re.MULTILINE))
    content = PGLOADER_CONFIG.read_text(encoding="utf-8")
    before, after = content.split("BEFORE LOAD DO")[1].split("AFTER LOAD DO")

    assert set(re.findall(r'RENAME COLUMN "(\w+)" TO', before)) == mixed_case
    assert set(re.findall(r'TO "(\w+)"', after)) == mixed_case


def test_verify_pg_migration_reports_a_column_missing_or_renamed() -> None:
    mod = _load_verify_module()

    diffs = mod.compare_column_names(
        {"lnm_statut": ["Description", "id_statut"], "lnm_promo": ["annee", "id_promo"]},
        {"lnm_statut": ["description", "id_statut"], "lnm_promo": ["id_promo"]},
    )

    assert [(d.table, d.kind, d.detail) for d in diffs] == [
        ("lnm_promo", "column_name", "annee : seulement dans MySQL"),
        ("lnm_statut", "column_name", "Description : seulement dans MySQL"),
        ("lnm_statut", "column_name", "description : seulement dans PostgreSQL"),
    ]


def test_pgloader_config_resets_the_identity_sequences_after_the_load() -> None:
    after_load = PGLOADER_CONFIG.read_text(encoding="utf-8").split("AFTER LOAD DO")[1]

    assert after_load.rstrip().endswith("$$ SELECT reset_identity_sequences() $$;")
    functions = (PG_MIGRATIONS_DIR / "R__identity_sequences.sql").read_text(encoding="utf-8")
    assert "CREATE OR REPLACE FUNCTION reset_identity_sequences()" in functions


def test_verify_pg_migration_reports_a_sequence_behind_its_column(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # SQLAlchemy n'est pas installé avec le lanceur.
    monkeypatch.setitem(sys.modules, "sqlalchemy", SimpleNamespace(text=str))
    mod = _load_verify_module()
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value = [("lnm_stage", "id_stage")]

    diffs = mod.fetch_lagging_sequences(engine)

    assert [(d.table, d.kind) for d in diffs] == [("lnm_stage", "sequence")]
    assert "next_id <= max_id" in str(connection.execute.call_args.args[0])


def test_verify_pg_migration_detects_match_and_diffs() -> None:
    mod = _load_verify_module()
    mysql_tables = {"lnm_etudiant": ["id_etudiant", "mobility_note"], "lnm_promo": ["id_promo"]}
    pg_tables = {"lnm_etudiant": ["id_etudiant", "mobility_note"], "lnm_promo": ["id_promo"]}
    counts = {"lnm_etudiant": 10, "lnm_promo": 2}
    sums = {
        ("lnm_etudiant", "id_etudiant"): Decimal("55"),
        ("lnm_etudiant", "mobility_note"): Decimal("140"),
        ("lnm_promo", "id_promo"): Decimal("3"),
    }

    diffs = mod.compare_databases(
        mysql_tables,
        pg_tables,
        counts.__getitem__,
        counts.__getitem__,
        lambda t, c: sums[(t, c)],
        lambda t, c: sums[(t, c)],
    )
    assert diffs == []

    bad_pg_tables = {"lnm_etudiant": ["id_etudiant", "mobility_note"], "extra_tbl": []}
    bad_counts = {"lnm_etudiant": 9, "lnm_promo": 2}
    bad_sums = {**sums, ("lnm_etudiant", "mobility_note"): Decimal("141")}
    diffs_bad = mod.compare_databases(
        mysql_tables,
        bad_pg_tables,
        counts.__getitem__,
        bad_counts.__getitem__,
        lambda t, c: sums[(t, c)],
        lambda t, c: bad_sums[(t, c)],
    )
    kinds = {d.kind for d in diffs_bad}
    assert kinds == {"missing_table", "extra_table", "row_count", "numeric_sum"}


def test_timestamps_keep_no_fraction_of_a_second_as_mysql_datetime_does() -> None:
    declared = [
        f"{path.name} : {line.strip()}"
        for path in sorted(PG_MIGRATIONS_DIR.glob("V*.sql"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if re.search(r"\bTIMESTAMP\b(?!\(0\))", line.split("--")[0])
    ]

    assert not declared, declared


def test_compose_renders_postgres_17_stack_when_db_engine_postgres() -> None:
    variables = compose_variables(ENV="dev", DB_ENGINE="postgres")
    rendered = yaml.safe_load(compose.render_compose(CONTAINERS["dev"], variables))
    services = rendered["services"]

    assert "data_postgres_test" in services
    assert "data_mysql_test" not in services
    assert "phpmyadmin_test" not in services

    pg = services["data_postgres_test"]
    assert pg["image"].startswith("docker.io/library/postgres:17-alpine@sha256:")
    assert pg["user"] == "70:70"
    assert "pg_isready" in pg["healthcheck"]["test"][1]
    assert "POSTGRES_INITDB_ARGS=--locale-provider=icu --icu-locale=und" in pg["environment"]

    fw = services["flyway_test"]
    assert fw["depends_on"]["data_postgres_test"]["condition"] == "service_healthy"
    assert any("jdbc:postgresql://" in env for env in fw["environment"])
    assert "../database/migrations-postgres:/flyway/sql:ro" in fw["volumes"]

    api_deps = services["backend_python_test"]["depends_on"]
    assert api_deps["data_postgres_test"]["condition"] == "service_healthy"
    assert api_deps["flyway_test"]["condition"] == "service_completed_successfully"


def test_db_engine_validation_and_dispatch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DB_ENGINE", raising=False)
    assert db_client.db_engine() == "mysql"
    assert db_client.is_postgres() is False

    monkeypatch.setenv("DB_ENGINE", "postgres")
    assert db_client.db_engine() == "postgres"
    assert db_client.is_postgres() is True

    monkeypatch.setenv("DB_ENGINE", "oracle")
    with pytest.raises(ValueError, match="DB_ENGINE"):
        db_client.db_engine()

    monkeypatch.setenv("DB_ENGINE", "postgres")
    called: list[str] = []
    monkeypatch.setattr(db_postgres, "ensure_postgres_api_user", lambda: called.append("api"))
    monkeypatch.setattr(
        db_postgres, "create_postgres_administrator", lambda _h: called.append("admin")
    )
    monkeypatch.setattr(db_postgres, "backup_postgres", lambda _p: called.append("backup"))
    monkeypatch.setattr(
        db_postgres, "extract_postgres_structure", lambda _p: called.append("struct")
    )
    monkeypatch.setenv("LEARNAGEMENT_ADMINISTRATOR_PASSWORD", "not-a-real-admin-pass")

    db.ensure_api_user()
    db.create_administrator()
    db.backup(tmp_path)
    db.extract_structure(tmp_path / "struct.sql")
    assert called == ["api", "admin", "backup", "struct"]


def test_flyway_and_secondary_keys_use_current_schema_on_postgres() -> None:
    seen_flyway_sql: list[str] = []

    def fake_pg_flyway_query(sql: str) -> list[list[str]]:
        seen_flyway_sql.append(sql)
        if "table_type = 'BASE TABLE'" in sql:
            return [["lnm_etudiant"]]
        if "information_schema.COLUMNS" in sql and "anonymized_at" in sql:
            return [["1"]]
        return []

    version = flyway.detect_baseline_version(fake_pg_flyway_query, engine="postgres")
    assert version == "0.4.6"
    assert all("DATABASE()" not in sql for sql in seen_flyway_sql)
    assert all("SHOW TABLES" not in sql for sql in seen_flyway_sql)
    assert any("current_schema()" in sql for sql in seen_flyway_sql)

    seen_sk_sql: list[str] = []
    created_views: list[str] = []

    def fake_pg_sk_query(sql: str) -> list[list[str]]:
        seen_sk_sql.append(sql)
        if "constraint_type = 'FOREIGN KEY'" in sql and "NOT IN" in sql and "GROUP BY" in sql:
            return []
        if "constraint_type = 'FOREIGN KEY'" in sql and "NOT IN" in sql:
            return [["lnm_statut"]]
        if "constraint_type = 'PRIMARY KEY'" in sql and "LOWER(tc.table_name)" in sql:
            return [["id_statut"]]
        if "secondary_%" in sql and "LOWER(tc.table_name)" in sql:
            return [["nom_statut"]]
        return []

    secondary_keys.sync_secondary_key_views(
        "learnagement", fake_pg_sk_query, created_views.append, engine="postgres"
    )
    assert all("`" not in sql for sql in seen_sk_sql)
    assert all("STATISTICS" not in sql for sql in seen_sk_sql)
    assert all("current_schema()" in sql for sql in seen_sk_sql)
    assert len(created_views) == 1
    assert "CREATE OR REPLACE VIEW ExplicitSecondaryKs_lnm_statut" in created_views[0]
