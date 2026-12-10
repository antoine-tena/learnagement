"""Tests de purge et d'export RGPD des données personnelles."""

import json
import logging
import subprocess
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from launcher import cli as cli_module
from launcher import personal_data

ROOT = Path(__file__).resolve().parents[2]


def test_cutoff_date_is_exact_in_paris() -> None:
    """Pile 365 jours (2025-09-01 pour 2026-09-01) est gardé ; 2025-08-31 est purgé."""
    today = date(2026, 9, 1)
    cutoff = personal_data.cutoff_date(365, today=today)
    assert cutoff == date(2025, 9, 1)
    assert date(2025, 8, 31) < cutoff
    assert not (date(2025, 9, 1) < cutoff)


def test_retention_days_from_env_validates_integer() -> None:
    assert personal_data.retention_days_from_env({}) == 365
    assert personal_data.retention_days_from_env({"DATA_RETENTION_DAYS": "180"}) == 180
    with pytest.raises(ValueError, match="DATA_RETENTION_DAYS"):
        personal_data.retention_days_from_env({"DATA_RETENTION_DAYS": "abc"})


def test_purge_dry_run_counts_without_writing_and_never_logs_names(
    caplog: pytest.LogCaptureFixture,
) -> None:
    executed: list[str] = []

    def fake_sql(sql: str) -> str:
        executed.append(sql)
        return "3\n"

    with caplog.at_level(logging.INFO, logger=personal_data.logger.name):
        count = personal_data.purge_personal_data(
            dry_run=True,
            today=date(2026, 9, 1),
            retention_days=365,
            sql_runner=fake_sql,
        )

    assert count == 3
    assert len(executed) == 1
    assert executed[0].startswith("SELECT COUNT(*) FROM `LNM_etudiant`")
    assert "date_fin_scolarite < '2025-09-01'" in executed[0]
    assert "anonymized_at IS NULL" in executed[0]
    assert "UPDATE" not in executed[0]
    assert "DELETE" not in executed[0]
    assert "3 étudiant(s)" in caplog.text


def test_purge_real_updates_student_and_deletes_absences_only() -> None:
    executed: list[str] = []

    def fake_sql(sql: str) -> str:
        executed.append(sql)
        return "2\n"

    count = personal_data.purge_personal_data(
        dry_run=False,
        today=date(2026, 9, 1),
        retention_days=365,
        sql_runner=fake_sql,
    )

    assert count == 2
    assert len(executed) == 1
    sql = executed[0]
    assert "START TRANSACTION;" in sql
    assert "DELETE a FROM `CLASS_absence` a" in sql
    assert "DELETE c FROM `LNM_calendar` c" in sql
    assert "UPDATE `LNM_etudiant` e" in sql
    assert "LNM_stage" not in sql
    assert "MOB_wishes" not in sql
    assert "LNM_enseignant" not in sql
    assert "LNM_administratif" not in sql


def test_purge_by_student_id_ignores_retention_delay() -> None:
    executed: list[str] = []

    def fake_sql(sql: str) -> str:
        executed.append(sql)
        return "1\n"

    count = personal_data.purge_personal_data(student_id=42, sql_runner=fake_sql)
    assert count == 1
    assert "id_etudiant = 42" in executed[0]
    assert "date_fin_scolarite <" not in executed[0]


def test_export_personal_data_returns_payload_or_raises_if_missing() -> None:
    sample = {
        "student": {"id_etudiant": 7, "nom": "Dupont", "prenom": "Alice"},
        "groups": [],
        "absences": [],
        "internships": [{"id_stage": 1, "entreprise": "Acme"}],
        "mobility_wishes": [],
        "mobility_assignments": [],
        "classical_evaluations": [],
        "competence_evaluations": [],
        "polypoints": [],
        "deliverables": [],
        "calendars": [],
    }
    assert (
        personal_data.export_personal_data(7, sql_runner=lambda _sql: json.dumps(sample)) == sample
    )

    with pytest.raises(LookupError, match="introuvable"):
        personal_data.export_personal_data(
            999, sql_runner=lambda _sql: json.dumps({"student": None})
        )


def test_cli_purge_and_export_commands(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(personal_data, "purge_personal_data", lambda **_kwargs: 4)
    monkeypatch.setattr(
        personal_data,
        "export_personal_data",
        lambda student_id: {"student": {"id_etudiant": student_id}, "internships": []},
    )

    runner = CliRunner()
    purge_res = runner.invoke(cli_module.cli, ["purge-personal-data", "--dry-run"])
    assert purge_res.exit_code == 0, purge_res.output
    assert "4 étudiant(s) éligible(s)" in purge_res.output

    out_file = tmp_path / "export.json"
    export_res = runner.invoke(
        cli_module.cli, ["export-personal-data", "12", "--output", str(out_file)]
    )
    assert export_res.exit_code == 0, export_res.output
    loaded: dict[str, Any] = json.loads(out_file.read_text(encoding="utf-8"))
    assert loaded["student"]["id_etudiant"] == 12


def test_backup_script_syntax_and_retention_cap() -> None:
    script = ROOT / "deploy" / "backup" / "backup.sh"
    syntax = subprocess.run(
        ["bash", "-n", str(script)], capture_output=True, text=True, check=False
    )
    assert syntax.returncode == 0, syntax.stderr

    # Vérifie le plafonnement : BACKUP_RETENTION_DAYS=500 avec DATA_RETENTION_DAYS=365 -> 396
    probe = (
        f"source <(sed '/^mkdir -p/,$d' {script}) && "
        "BACKUP_RETENTION_DAYS=500 DATA_RETENTION_DAYS=365 effective_backup_retention_days"
    )
    res = subprocess.run(["bash", "-c", probe], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "396"
