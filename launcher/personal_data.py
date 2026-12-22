"""Conservation et droit d'accès/effacement RGPD des données personnelles des étudiants."""

import json
import logging
import os
import subprocess
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from launcher import db

logger = logging.getLogger(__name__)

PARIS = ZoneInfo("Europe/Paris")
DEFAULT_RETENTION_DAYS = 365
ANONYMIZED_LAST_NAME = "ANONYME"
ANONYMIZED_MAIL_DOMAIN = "anonymized.invalid"

type SqlRunner = Callable[[str], str]


def retention_days_from_env(environ: Mapping[str, str] | None = None) -> int:
    """Lit `DATA_RETENTION_DAYS` depuis l'environnement (365 jours par défaut)."""
    source = os.environ if environ is None else environ
    raw = source.get("DATA_RETENTION_DAYS", str(DEFAULT_RETENTION_DAYS)).strip()
    if not raw.isdigit():
        raise ValueError(f"DATA_RETENTION_DAYS invalide : {raw!r} (entier positif ou nul attendu)")
    return int(raw)


def cutoff_date(retention_days: int, today: date | None = None) -> date:
    """Date limite en Europe/Paris : strictement avant elle, l'étudiant est éligible à la purge."""
    reference = datetime.now(PARIS).date() if today is None else today
    return reference - timedelta(days=retention_days)


def run_sql(sql: str) -> str:
    """Exécute un script SQL dans le conteneur MySQL de l'instance et retourne stdout."""
    result = subprocess.run(
        [
            *db._exec_in_mysql(),
            "mysql",
            "--default-character-set=utf8mb4",
            "-N",
            "-B",
            "-u",
            os.environ["MYSQL_USER_LOGIN"],
            os.environ["MYSQL_DB"],
        ],
        input=sql,
        capture_output=True,
        text=True,
        env=db._client_env(),
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"mysql exited with {result.returncode}")
    return result.stdout


def _target_where_clause(
    retention_days: int,
    *,
    student_id: int | None = None,
    today: date | None = None,
) -> str:
    if student_id is not None:
        return f"anonymized_at IS NULL AND id_etudiant = {int(student_id)}"
    limit = cutoff_date(retention_days, today=today)
    return (
        "anonymized_at IS NULL "
        "AND date_fin_scolarite IS NOT NULL "
        f"AND date_fin_scolarite < '{limit.isoformat()}'"
    )


def purge_personal_data(
    *,
    dry_run: bool = False,
    student_id: int | None = None,
    today: date | None = None,
    retention_days: int | None = None,
    sql_runner: SqlRunner = run_sql,
) -> int:
    """Anonymise les étudiants sortis depuis plus de `DATA_RETENTION_DAYS` (ou `student_id`).

    Supprime leurs absences et liens de calendrier, garde leurs stages et vœux de mobilité
    rattachés à l'entrée anonymisée, et ne journalise que le nombre de personnes traitées.
    """
    days = retention_days_from_env() if retention_days is None else retention_days
    where_clause = _target_where_clause(days, student_id=student_id, today=today)

    if dry_run:
        count_sql = f"SELECT COUNT(*) FROM `LNM_etudiant` WHERE {where_clause};\n"
        raw_count = sql_runner(count_sql).strip().splitlines()
        count = int(raw_count[-1]) if raw_count else 0
        logger.info("Simulation purge données personnelles : %d étudiant(s) éligible(s)", count)
        return count

    purge_sql = f"""
START TRANSACTION;
CREATE TEMPORARY TABLE `_purge_targets` (`id_etudiant` INT PRIMARY KEY);
INSERT INTO `_purge_targets` (`id_etudiant`)
SELECT `id_etudiant`
FROM `LNM_etudiant`
WHERE {where_clause};

DELETE a FROM `CLASS_absence` a
INNER JOIN `_purge_targets` t ON a.`id_etudiant` = t.`id_etudiant`;

DELETE c FROM `LNM_calendar` c
INNER JOIN `_purge_targets` t ON c.`id_etudiant` = t.`id_etudiant`;

UPDATE `LNM_etudiant` e
INNER JOIN `_purge_targets` t ON e.`id_etudiant` = t.`id_etudiant`
SET e.`nom` = '{ANONYMIZED_LAST_NAME}',
    e.`prenom` = CONCAT('ETU-', e.`id_etudiant`),
    e.`mail` = CONCAT('anonyme-', e.`id_etudiant`, '@{ANONYMIZED_MAIL_DOMAIN}'),
    e.`login` = NULL,
    e.`password` = NULL,
    e.`password_updated` = 0,
    e.`intern_account` = 0,
    e.`anonymized_at` = UTC_TIMESTAMP();

SELECT COUNT(*) FROM `_purge_targets`;
DROP TEMPORARY TABLE `_purge_targets`;
COMMIT;
"""
    lines = sql_runner(purge_sql).strip().splitlines()
    count = int(lines[-1]) if lines else 0
    logger.info("Purge données personnelles : %d étudiant(s) anonymisé(s)", count)
    return count


def export_personal_data(student_id: int, *, sql_runner: SqlRunner = run_sql) -> dict[str, Any]:
    """Exporte en dictionnaire JSON-sérialisable toutes les données d'un étudiant (RGPD)."""
    sid = int(student_id)
    export_sql = f"""
SELECT JSON_OBJECT(
    'student', (
        SELECT JSON_OBJECT(
            'id_etudiant', e.`id_etudiant`,
            'nom', e.`nom`,
            'prenom', e.`prenom`,
            'mail', e.`mail`,
            'login', e.`login`,
            'intern_account', e.`intern_account`,
            'id_promo', e.`id_promo`,
            'id_origine', e.`id_origine`,
            'date_fin_scolarite', DATE_FORMAT(e.`date_fin_scolarite`, '%Y-%m-%d'),
            'anonymized_at', DATE_FORMAT(e.`anonymized_at`, '%Y-%m-%dT%H:%i:%sZ'),
            'mobility_completed', e.`mobility_completed`,
            'mobility_note', e.`mobility_note`,
            'mobility_z_score', e.`mobility_z_score`
        )
        FROM `LNM_etudiant` e
        WHERE e.`id_etudiant` = {sid}
    ),
    'groups', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_groupe', g.`id_groupe`,
            'nom_groupe', g.`nom_groupe`,
            'id_promo', g.`id_promo`,
            'id_groupe_type', g.`id_groupe_type`
        ))
        FROM `LNM_etudiant_as_groupe` eg
        JOIN `LNM_groupe` g ON g.`id_groupe` = eg.`id_groupe`
        WHERE eg.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'absences', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_session', a.`id_session`,
            'id_module_sequence', s.`id_module_sequence`,
            'schedule', DATE_FORMAT(s.`schedule`, '%Y-%m-%dT%H:%i:%s')
        ))
        FROM `CLASS_absence` a
        JOIN `CLASS_session` s ON s.`id_session` = a.`id_session`
        WHERE a.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'internships', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_stage', st.`id_stage`,
            'entreprise', st.`entreprise`,
            'intitule', st.intitule,
            'description', st.`description`,
            'adresse', st.`adresse`,
            'ville', st.`ville`,
            'code_postal', st.`code_postal`,
            'pays', st.`pays`,
            'date_debut', DATE_FORMAT(st.`date_debut`, '%Y-%m-%d'),
            'date_fin', DATE_FORMAT(st.`date_fin`, '%Y-%m-%d'),
            'nature', st.`nature`,
            'id_enseignant', st.`id_enseignant`
        ))
        FROM `LNM_stage` st
        WHERE st.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'mobility_wishes', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_wish', w.`id_wish`,
            'id_partner_university', w.`id_partner_university`,
            'partner_university', pu.`name`,
            'id_semestre', w.`id_semestre`,
            'priority', w.`priority`,
            'submission_date', DATE_FORMAT(w.`submission_date`, '%Y-%m-%dT%H:%i:%s')
        ))
        FROM `MOB_wish` w
        JOIN `MOB_partner_university` pu ON pu.`id_partner_university` = w.`id_partner_university`
        WHERE w.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'mobility_assignments', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_assignment', ma.`id_assignment`,
            'id_partner_university', ma.`id_partner_university`,
            'partner_university', pu.`name`,
            'id_semestre', ma.`id_semestre`,
            'status', ma.`status`
        ))
        FROM `MOB_assignment` ma
        JOIN `MOB_partner_university` pu ON pu.`id_partner_university` = ma.`id_partner_university`
        WHERE ma.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'classical_evaluations', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_classical_evaluation', ce.`id_classical_evaluation`,
            'id_evaluation_type', ce.`id_evaluation_type`,
            'evaluation', ce.`evaluation`,
            'assessment_status', ce.`assessment_status`,
            'date', DATE_FORMAT(ce.`date`, '%Y-%m-%dT%H:%i:%s'),
            'id_module', ce.`id_module`
        ))
        FROM `ETU_classical_evaluation` ce
        WHERE ce.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'competence_evaluations', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_competence_evaluation', cpe.`id_competence_evaluation`,
            'id_apprentissage_critique', cpe.`id_apprentissage_critique`,
            'id_evaluation_type', cpe.`id_evaluation_type`,
            'evaluation', cpe.`evaluation`,
            'date', DATE_FORMAT(cpe.`date`, '%Y-%m-%dT%H:%i:%s')
        ))
        FROM `ETU_competence_evaluation` cpe
        WHERE cpe.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'polypoints', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_polypoint', p.`id_polypoint`,
            'intitule', p.`intitule`,
            'tache', p.`tache`,
            'nb_point', p.`nb_point`,
            'annee_universitaire', p.`annee_universitaire`
        ))
        FROM `ETU_polypoint` p
        WHERE p.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'deliverables', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_rendu_module', r.`id_rendu_module`,
            'date_depot', DATE_FORMAT(r.`date_depot`, '%Y-%m-%d'),
            'avancement', r.`avancement`
        ))
        FROM `LNM_rendu_module_as_etudiant` r
        WHERE r.`id_etudiant` = {sid}
    ), JSON_ARRAY()),
    'calendars', COALESCE((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id_calendar', cal.`id_calendar`,
            'url_name', cal.`url_name`,
            'url', cal.`url`
        ))
        FROM `LNM_calendar` cal
        WHERE cal.`id_etudiant` = {sid}
    ), JSON_ARRAY())
);
"""
    raw = sql_runner(export_sql).strip()
    if not raw:
        raise LookupError(f"Étudiant {sid} introuvable")
    payload: dict[str, Any] = json.loads(raw)
    if payload.get("student") is None:
        raise LookupError(f"Étudiant {sid} introuvable")
    return payload
