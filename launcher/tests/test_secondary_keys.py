"""Tests unitaires de la construction des vues ExplicitSecondaryKs_*."""

import logging
from typing import Any

import pytest

from launcher.secondary_keys import build_secondary_key_view_sql, sync_secondary_key_views


def test_build_secondary_key_view_sql_joins_foreign_keys() -> None:
    def query_rows(sql: str) -> list[list[str]]:
        if "COLUMN_KEY = 'PRI'" in sql:
            if "LNM_etudiant" in sql:
                return [["id_etudiant"]]
            if "LNM_promo" in sql:
                return [["id_promo"]]
        if "INDEX_NAME = 'SECONDARY'" in sql:
            if "LNM_etudiant" in sql:
                return [["nom"], ["prenom"], ["id_promo"]]
            if "LNM_promo" in sql:
                return [["nom_promo"]]
        if "REFERENCED_TABLE_SCHEMA" in sql:
            if "LNM_etudiant" in sql:
                return [["id_promo", "LNM_promo"]]
            return []
        return []

    sql = build_secondary_key_view_sql(query_rows, "learnagement", "LNM_etudiant")
    assert sql.startswith("CREATE OR REPLACE VIEW ExplicitSecondaryKs_LNM_etudiant AS ")
    assert "CONCAT_WS(' ', LNM_etudiant.nom, LNM_etudiant.prenom, LNM_promo.nom_promo)" in sql
    assert "JOIN LNM_promo ON LNM_promo.id_promo = LNM_etudiant.id_promo" in sql


def test_sync_secondary_key_views_logs_warnings_and_creates_views(
    caplog: pytest.LogCaptureFixture,
) -> None:
    executed: list[str] = []

    def query_rows(sql: str) -> list[list[str]]:
        if "CONSTRAINT_NAME` = 'SECONDARY'" in sql:
            return [["LNM_bad"]]
        if "TRIM(SUBSTR(TABLE_NAME" in sql:
            return [["LNM_wrong_pk"]]
        if "CONSTRAINT_NAME` LIKE 'FK%'" in sql and "NOT IN" in sql and "GROUP BY" in sql:
            return [["LNM_filiere"]]
        if "CONSTRAINT_NAME` LIKE 'FK%'" in sql and "NOT IN" in sql:
            return [["LNM_statut"]]
        if "COLUMN_KEY = 'PRI'" in sql:
            return [["id_filiere"]] if "LNM_filiere" in sql else [["id_statut"]]
        if "INDEX_NAME = 'SECONDARY'" in sql:
            return [["nom_filiere"]] if "LNM_filiere" in sql else [["nom_statut"]]
        if "REFERENCED_TABLE_SCHEMA" in sql:
            return []
        return []

    with caplog.at_level(logging.WARNING):
        sync_secondary_key_views("learnagement", query_rows, executed.append)

    messages = [record.getMessage() for record in caplog.records]
    assert any("init.table_without_secondary_key: LNM_bad" in msg for msg in messages)
    assert any("init.primary_key_misnamed: LNM_wrong_pk" in msg for msg in messages)
    assert len(executed) == 2
    assert "ExplicitSecondaryKs_LNM_filiere" in executed[0]
    assert "ExplicitSecondaryKs_LNM_statut" in executed[1]


def test_sync_secondary_key_views_continues_after_single_table_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    executed: list[str] = []

    def query_rows(sql: str) -> list[list[str]]:
        if "CONSTRAINT_NAME` LIKE 'FK%'" in sql and "GROUP BY" in sql:
            return [["LNM_broken"]]
        if "CONSTRAINT_NAME` LIKE 'FK%'" in sql and "NOT IN" in sql:
            return [["LNM_ok"]]
        if "COLUMN_KEY = 'PRI'" in sql:
            return [] if "LNM_broken" in sql else [["id_ok"]]
        if "INDEX_NAME = 'SECONDARY'" in sql:
            return [["nom_ok"]]
        return []

    def execute_sql(sql: str) -> Any:
        executed.append(sql)

    with caplog.at_level(logging.ERROR):
        sync_secondary_key_views("learnagement", query_rows, execute_sql)

    assert len(executed) == 1
    assert "ExplicitSecondaryKs_LNM_ok" in executed[0]
    assert any(
        "init.secondary_key_view_failed: LNM_broken" in r.getMessage() for r in caplog.records
    )


def test_postgres_view_keeps_the_case_of_the_names() -> None:
    def query_rows(sql: str) -> list[list[str]]:
        if "PRIMARY KEY" in sql:
            return [["id_statut"]]
        if "secondary_%" in sql:
            return [["Description"]]
        return []

    sql = build_secondary_key_view_sql(query_rows, "learnagement", "lnm_statut", engine="postgres")

    assert 'CONCAT_WS(\' \', lnm_statut."Description") AS "ExplicitSecondaryK"' in sql
