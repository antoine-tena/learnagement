"""Tests d'intégration RGPD sur une base MySQL 8.4 jetable avec migrations Flyway."""

import json
import logging
import os
import shutil
import subprocess
import time
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from launcher import personal_data

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = ROOT / "database" / "migrations"
MYSQL_IMAGE = "docker.io/library/mysql:8.4"
FLYWAY_IMAGE = "docker.io/flyway/flyway:11-alpine"
ROOT_PW = "testrootpw"
DB_NAME = "learnagement"
TODAY = date(2026, 9, 1)

SEED_SQL = """
INSERT INTO `LNM_groupe_type` (`id_groupe_type`, `groupe_type`) VALUES (1, 'CM');
INSERT INTO `LNM_promo` (`id_promo`, `annee`, `site`, `nbGroupeCM`, `nbGroupeTD`, `nbGroupeTP`)
VALUES (1, 2025, 'Annecy', 1, 1, 1);
INSERT INTO `LNM_groupe` (`id_groupe`, `nom_groupe`, `id_promo`, `id_groupe_type`)
VALUES (1, 'CM1', 1, 1);
INSERT INTO `LNM_semestre` (`id_semestre`, `semestre`) VALUES (1, 'S8');
INSERT INTO `MAQUETTE_discipline` (`id_discipline`, `nom`) VALUES (1, 'INFO');
INSERT INTO `MAQUETTE_module` (`id_module`, `code_module`, `nom`, `id_discipline`, `id_semestre`)
VALUES (1, 'INFO1', 'Info 1', 1, 1);
INSERT INTO `MAQUETTE_module_sequencage`
    (`id_module_sequencage`, `id_module`, `nombre`, `id_groupe_type`, `duree_h`)
VALUES (1, 1, 1, 1, 1.5);
INSERT INTO `CLASS_session` (`id_session`, `id_module_sequence`, `id_groupe`, `schedule`)
SELECT 1, `id_module_sequence`, 1, '2025-05-10 10:00:00'
FROM `MAQUETTE_module_sequence` WHERE `id_module_sequencage` = 1 LIMIT 1;

INSERT INTO `LNM_enseignant`
    (`id_enseignant`, `prenom`, `nom`, `mail`, `login`, `intern_account`, `password`,
     `service statutaire`, `decharge`)
VALUES (10, 'Claire', 'Prof', 'claire.prof@example.org', 'cprof', 1, 'hash_prof', 192, 0);

INSERT INTO `LNM_administratif`
    (`id_administratif`, `nom`, `prenom`, `mail`, `login`, `intern_account`, `password`)
VALUES (20, 'Admin', 'Marc', 'marc.admin@example.org', 'madmin', 1, 'hash_admin');

INSERT INTO `LNM_etudiant`
    (`id_etudiant`, `nom`, `prenom`, `mail`, `login`, `intern_account`, `password`,
     `password_updated`, `id_promo`, `date_fin_scolarite`)
VALUES
    (1, 'Sorti', 'Ancien', 'ancien@example.org', 'sancien', 1, 'hash1', 1, 1, '2025-08-31'),
    (2, 'Limite', 'Pile', 'pile@example.org', 'lpile', 1, 'hash2', 1, 1, '2025-09-01'),
    (3, 'Actuel', 'Courant', 'courant@example.org', 'acourant', 1, 'hash3', 1, 1, NULL);

INSERT INTO `CLASS_absence` (`id_session`, `id_etudiant`) VALUES (1, 1), (1, 2), (1, 3);
INSERT INTO `LNM_calendar` (`url_name`, `id_etudiant`, `url`) VALUES
    ('cal1', 1, 'https://example.org/cal1.ics'),
    ('cal2', 2, 'https://example.org/cal2.ics'),
    ('cal3', 3, 'https://example.org/cal3.ics');
INSERT INTO `LNM_calendar` (`url_name`, `id_enseignant`, `url`)
VALUES ('calprof', 10, 'https://example.org/prof.ics');
INSERT INTO `LNM_calendar` (`url_name`, `id_administratif`, `url`)
VALUES ('caladmin', 20, 'https://example.org/admin.ics');

INSERT INTO `LNM_stage`
    (`id_stage`, `entreprise`, `intitule`, `description`, `ville`, `date_debut`, `date_fin`,
     `nature`, `id_etudiant`, `id_enseignant`)
VALUES
    (1, 'Acme SA', 'Stage Ancien', 'Desc', 'Annecy', '2025-02-01', '2025-06-30', 'Ouvrier', 1, 10),
    (2, 'Beta SA', 'Stage Pile', 'Desc', 'Annecy', '2025-02-01', '2025-06-30', 'Ouvrier', 2, 10),
    (3, 'Gamma SA', 'Stage Actuel', 'Desc', 'Annecy', '2026-02-01', '2026-06-30', 'Ouvrier', 3, 10);

INSERT INTO `MOB_partner_university`
    (`id_partner_university`, `name`, `code`, `country`, `latitude`, `longitude`)
VALUES (1, 'EPFL', 'CH-EPFL', 'Suisse', 46.519100, 6.566800);
INSERT INTO `MOB_wish`
    (`id_wish`, `id_etudiant`, `id_partner_university`, `id_semestre`, `priority`)
VALUES (1, 1, 1, 1, 1);
"""


def _container_engine() -> str | None:
    for tool in ("podman", "docker"):
        found = shutil.which(tool)
        if found and all(
            subprocess.run(
                [found, "image", "exists", img], capture_output=True, check=False
            ).returncode
            == 0
            for img in (MYSQL_IMAGE, FLYWAY_IMAGE)
        ):
            return found
    return None


ENGINE = _container_engine()
pytestmark = pytest.mark.skipif(
    ENGINE is None, reason="podman/docker avec images mysql:8.4 et flyway:11-alpine requis"
)


def _run_cli(args: list[str], *, input_text: str | None = None, check: bool = True) -> str:
    assert ENGINE is not None
    res = subprocess.run(
        [ENGINE, *args], input=input_text, capture_output=True, text=True, check=False
    )
    if check and res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip())
    return res.stdout


def _wait_mysql(container: str) -> None:
    cmd = ["exec", "-i", container, "mysql", "-uroot", f"-p{ROOT_PW}", DB_NAME]
    for _ in range(60):
        try:
            _run_cli(cmd, input_text="SELECT 1;\n")
            return
        except RuntimeError:
            time.sleep(1)
    raise RuntimeError("MySQL 8.4 n'a pas démarré à temps")


@pytest.fixture(scope="module")
def mysql_runner() -> Iterator[personal_data.SqlRunner]:
    """Lance une MySQL 8.4 jetable au dernier schéma, celui que l'export lit."""
    container = f"learnagement-t73-{os.getpid()}-{int(time.time() * 1000)}"
    _run_cli(
        [
            "run",
            "-d",
            "--rm",
            "--name",
            container,
            "-e",
            f"MYSQL_ROOT_PASSWORD={ROOT_PW}",
            "-e",
            f"MYSQL_DATABASE={DB_NAME}",
            MYSQL_IMAGE,
        ]
    )
    try:
        _wait_mysql(container)
        _run_cli(
            [
                "run",
                "--rm",
                "--network",
                f"container:{container}",
                "-v",
                f"{MIGRATIONS_DIR}:/flyway/sql:ro,Z",
                FLYWAY_IMAGE,
                f"-url=jdbc:mysql://127.0.0.1:3306/{DB_NAME}?allowPublicKeyRetrieval=true&useSSL=false",
                "-user=root",
                f"-password={ROOT_PW}",
                "migrate",
            ]
        )
        mysql_cmd = [
            "exec",
            "-i",
            container,
            "mysql",
            "--default-character-set=utf8mb4",
            "-N",
            "-B",
            "-uroot",
            f"-p{ROOT_PW}",
            DB_NAME,
        ]

        def runner(sql: str) -> str:
            return _run_cli(mysql_cmd, input_text=sql)

        runner(SEED_SQL)
        yield runner
    finally:
        _run_cli(["rm", "-f", container], check=False)


def _student_row(runner: personal_data.SqlRunner, student_id: int) -> list[str]:
    sql = (
        "SELECT nom, prenom, mail, COALESCE(login, 'NULL'), COALESCE(password, 'NULL'), "
        "password_updated, intern_account, IF(anonymized_at IS NULL, 'NULL', 'SET') "
        f"FROM `LNM_etudiant` WHERE id_etudiant = {student_id};\n"
    )
    return runner(sql).strip().split("\t")


def _count(runner: personal_data.SqlRunner, table: str, where: str) -> int:
    return int(runner(f"SELECT COUNT(*) FROM `{table}` WHERE {where};\n").strip())


def _assert_staff_untouched(runner: personal_data.SqlRunner) -> None:
    prof = runner("SELECT nom, prenom, mail, login FROM `LNM_enseignant`;\n").strip()
    admin = runner("SELECT nom, prenom, mail, login FROM `LNM_administratif`;\n").strip()
    assert prof == "Prof\tClaire\tclaire.prof@example.org\tcprof"
    assert admin == "Admin\tMarc\tmarc.admin@example.org\tmadmin"
    assert _count(runner, "LNM_calendar", "id_enseignant = 10") == 1
    assert _count(runner, "LNM_calendar", "id_administratif = 20") == 1


def _assert_exported_before_purge(runner: personal_data.SqlRunner) -> None:
    exported = personal_data.export_personal_data(1, sql_runner=runner)
    assert exported["student"]["nom"] == "Sorti"
    assert exported["student"]["date_fin_scolarite"] == "2025-08-31"
    assert len(exported["absences"]) == 1
    assert exported["internships"][0]["entreprise"] == "Acme SA"
    assert exported["mobility_wishes"][0]["partner_university"] == "EPFL"
    assert len(exported["calendars"]) == 1
    json.dumps(exported)


def test_flyway_applies_migrations_by_version_number(
    mysql_runner: personal_data.SqlRunner,
) -> None:
    """V0.5.12 passe après V0.5.9, alors que le nom la rangerait avant V0.5.2."""
    history = mysql_runner(
        "SELECT version FROM flyway_schema_history WHERE version IS NOT NULL "
        "ORDER BY installed_rank;\n"
    ).split()
    by_number = sorted(history, key=lambda version: [int(part) for part in version.split(".")])

    assert history == by_number
    assert history != sorted(history), "aucun numéro à deux chiffres : l'ordre n'est pas éprouvé"


def test_purge_six_cases_and_export_on_mysql(
    mysql_runner: personal_data.SqlRunner,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Vérifie les 6 cas du tableau T-73 et l'export JSON sur une vraie MySQL 8.4."""
    before_students = mysql_runner("SELECT * FROM `LNM_etudiant` ORDER BY id_etudiant;\n")
    before_absences = _count(mysql_runner, "CLASS_absence", "1 = 1")

    # 1. --dry-run : compte 1 (étudiant 1 sorti le 2025-08-31), base inchangée.
    dry_count = personal_data.purge_personal_data(
        dry_run=True, today=TODAY, retention_days=365, sql_runner=mysql_runner
    )
    assert dry_count == 1
    assert mysql_runner("SELECT * FROM `LNM_etudiant` ORDER BY id_etudiant;\n") == before_students
    assert _count(mysql_runner, "CLASS_absence", "1 = 1") == before_absences

    _assert_exported_before_purge(mysql_runner)

    # 2. Purge réelle : seul l'étudiant sorti le 2025-08-31 est traité ; aucun nom dans les logs.
    with caplog.at_level(logging.INFO, logger=personal_data.logger.name):
        count = personal_data.purge_personal_data(
            dry_run=False, today=TODAY, retention_days=365, sql_runner=mysql_runner
        )
    assert count == 1
    for secret in ("Sorti", "Ancien", "ancien@example.org", "sancien"):
        assert secret not in caplog.text

    assert _student_row(mysql_runner, 1) == [
        "ANONYME",
        "ETU-1",
        "anonyme-1@anonymized.invalid",
        "NULL",
        "NULL",
        "0",
        "0",
        "SET",
    ]
    assert _count(mysql_runner, "CLASS_absence", "id_etudiant = 1") == 0
    assert _count(mysql_runner, "LNM_calendar", "id_etudiant = 1") == 0
    assert _count(mysql_runner, "LNM_stage", "id_etudiant = 1") == 1
    assert _count(mysql_runner, "MOB_wish", "id_etudiant = 1") == 1

    # 3. Sorti le 2025-09-01 (pile 365 j) et inscrit cette année : gardés tels quels.
    expected_2 = ["Limite", "Pile", "pile@example.org", "lpile", "hash2", "1", "1", "NULL"]
    expected_3 = ["Actuel", "Courant", "courant@example.org", "acourant", "hash3", "1", "1", "NULL"]
    assert _student_row(mysql_runner, 2) == expected_2
    assert _student_row(mysql_runner, 3) == expected_3
    assert _count(mysql_runner, "CLASS_absence", "id_etudiant IN (2, 3)") == 2
    _assert_staff_untouched(mysql_runner)

    # 4. Deuxième passage le même jour : rien de plus traité.
    second_count = personal_data.purge_personal_data(
        dry_run=False, today=TODAY, retention_days=365, sql_runner=mysql_runner
    )
    assert second_count == 0

    # 5. Export après purge et effacement à la demande (--student-id) sans attendre la durée.
    exported_after: dict[str, Any] = personal_data.export_personal_data(1, sql_runner=mysql_runner)
    assert exported_after["student"]["nom"] == "ANONYME"
    assert exported_after["absences"] == []
    assert exported_after["calendars"] == []
    assert len(exported_after["internships"]) == 1

    assert personal_data.purge_personal_data(student_id=3, sql_runner=mysql_runner) == 1
    assert _student_row(mysql_runner, 3)[0] == "ANONYME"
    with pytest.raises(LookupError, match="introuvable"):
        personal_data.export_personal_data(999, sql_runner=mysql_runner)
