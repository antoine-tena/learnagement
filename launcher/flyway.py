"""Orchestration Flyway : détection de base existante (baseline) et migrations."""

import logging
import os
import subprocess
from collections.abc import Callable

from launcher.config import GREEN, NC
from launcher.docker import DOCKER_DIR, compose_command

logger = logging.getLogger(__name__)

FLYWAY_HISTORY_TABLE = "flyway_schema_history"
LEGACY_TRIGGERS = (
    "generate_sequence_from_sequencage",
    "update_sequence_intervenant_from_sequencage",
    "generate_seance_from_sequence",
    "update_session_intervenant_from_sequence",
)


def _has_table(query_rows: Callable[[str], list[list[str]]], table: str) -> bool:
    rows = query_rows(
        "SELECT 1 FROM information_schema.TABLES "
        f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = '{table}' LIMIT 1;"
    )
    return bool(rows)


def _has_column(query_rows: Callable[[str], list[list[str]]], table: str, column: str) -> bool:
    rows = query_rows(
        "SELECT 1 FROM information_schema.COLUMNS "
        f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = '{table}' "
        f"AND COLUMN_NAME = '{column}' LIMIT 1;"
    )
    return bool(rows)


def _has_routine(query_rows: Callable[[str], list[list[str]]], routine: str) -> bool:
    rows = query_rows(
        "SELECT 1 FROM information_schema.ROUTINES "
        f"WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_NAME = '{routine}' LIMIT 1;"
    )
    return bool(rows)


def detect_baseline_version(query_rows: Callable[[str], list[list[str]]]) -> str | None:
    """Retourne la version de baseline d'une base existante sans historique, sinon None."""
    if _has_table(query_rows, FLYWAY_HISTORY_TABLE):
        return None
    if not query_rows("SHOW TABLES;"):
        return None

    if _has_column(query_rows, "LNM_etudiant", "anonymized_at"):
        return "0.4.6"
    if _has_table(query_rows, "LNM_revoked_token"):
        return "0.4.5"
    if _has_table(query_rows, "LNM_project_pass"):
        return "0.4.4"
    if _has_routine(query_rows, "assert_person_in_one_table"):
        return "0.4.3"
    if _has_table(query_rows, "LNM_account_activation"):
        return "0.4.2"
    if _has_table(query_rows, "LNM_responsabilite"):
        unfixed = query_rows(
            "SELECT 1 FROM MAQUETTE_module "
            "WHERE nom = 'Analyse et front_DashPlotly de données' LIMIT 1;"
        )
        return "0.4.0" if unfixed else "0.4.1"

    checks: tuple[tuple[str, Callable[[], bool]], ...] = (
        ("0.3.8", lambda: _has_column(query_rows, "LNM_etudiant", "login")),
        ("0.3.0", lambda: _has_table(query_rows, "LNM_enseignant_responsabilites")),
        (
            "0.2.8",
            lambda: (
                _has_table(query_rows, "MOB_partner_university")
                and not _has_column(query_rows, "MOB_partner_university", "S8_MM")
            ),
        ),
        ("0.2.2", lambda: _has_table(query_rows, "MOB_partner_university_places")),
        ("0.2.1", lambda: _has_table(query_rows, "LNM_calendar")),
        ("0.2.0", lambda: _has_column(query_rows, "LNM_etudiant", "loggin")),
        (
            "0.1.8",
            lambda: (
                _has_table(query_rows, "MAQUETTE_module")
                and not _has_column(query_rows, "MAQUETTE_module", "hTPTD")
            ),
        ),
    )
    for version, predicate in checks:
        if predicate():
            return version
    return "0.0.0"


def drop_legacy_triggers(execute_sql: Callable[[str], None]) -> None:
    """Supprime les triggers de l'ancien V0.99.0 avant que R__trigger_init.sql ne les recrée."""
    sql = "\n".join(f"DROP TRIGGER IF EXISTS `{name}`;" for name in LEGACY_TRIGGERS)
    execute_sql(sql)


def run_flyway(*args: str) -> None:
    """Exécute le service compose `flyway_<instance>` avec la sous-commande donnée."""
    service = f"flyway_{os.environ['INSTANCE_NAME']}"
    subprocess.run(
        [*compose_command(), "run", "--rm", "--no-deps", service, *args],
        cwd=DOCKER_DIR,
        check=True,
    )


def apply_migrations(
    query_rows: Callable[[str], list[list[str]]],
    execute_sql: Callable[[str], None],
    runner: Callable[..., None] = run_flyway,
) -> bool:
    """Pose la baseline si la base existe sans historique, puis exécute `flyway migrate`.

    Retourne True si la base était vide avant migration (première initialisation).
    """
    was_empty = not query_rows("SHOW TABLES;")
    baseline_version = detect_baseline_version(query_rows)
    if baseline_version is not None:
        logger.info(
            "%sBase existante sans %s : baseline à v%s%s",
            GREEN,
            FLYWAY_HISTORY_TABLE,
            baseline_version,
            NC,
        )
        drop_legacy_triggers(execute_sql)
        runner("baseline", f"-baselineVersion={baseline_version}")
    runner("migrate")
    return was_empty
