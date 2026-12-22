"""La vie fictive des promos : stages, vœux de mobilité, séances et absences."""

import random
from datetime import date, datetime, time, timedelta

from launcher.fake_data.people import Person, Student
from launcher.fake_data.public_set import (
    COHORT_GROUP_TYPE,
    LECTURE_SESSION_TYPE,
    PUBLIC_PARTNER_UNIVERSITIES,
    partner_university_id,
)
from launcher.fake_data.sql import Raw, SqlValue, insert
from launcher.fake_data.vocabulary import (
    CITIES,
    COMPANIES,
    INTERNSHIP_TITLES,
    InternshipNature,
)

INTERNSHIP_YEARS = {4: InternshipNature.ASSISTANT_ENGINEER, 5: InternshipNature.END_OF_STUDIES}
INTERNSHIP_WEEKS = {4: 12, 5: 24}
MOBILITY_YEAR = 4
MOBILITY_SEMESTER = 8
WISHES_PER_STUDENT = 3
LECTURES_PER_MODULE = 4
LECTURE_HOURS = 2
ABSENCE_ONE_IN = 15
SCHOOL_YEAR_START = date(2026, 9, 7)  # un lundi
SCHOOL_DAYS = 150
DAYS_PER_SCHOOL_WEEK = 5
WEEKEND_DAYS = 2
SESSION_HOUR = time(8)


def internships(rng: random.Random, students: list[Student], teachers: list[Person]) -> str:
    """Un stage par étudiant de 4e et 5e année, suivi par un enseignant."""
    placements = [(company, city) for company in COMPANIES for city in CITIES]
    rows: list[list[SqlValue]] = []
    for index, student in enumerate(s for s in students if s.cohort.year in INTERNSHIP_YEARS):
        company, city = placements[index % len(placements)]
        title = rng.choice(INTERNSHIP_TITLES)
        start = date(2027, 4, 5) + timedelta(weeks=rng.randrange(4))
        weeks = INTERNSHIP_WEEKS[student.cohort.year]
        rows.append([
            f"{company} — {city.name}", title, f"Stage fictif : {title.lower()}.",
            None, city.name, city.postcode, city.country, start, start + timedelta(weeks=weeks),
            INTERNSHIP_YEARS[student.cohort.year].value, student.id, rng.choice(teachers).id,
        ])  # fmt: skip
    columns = (
        "entreprise", "intitule", "description", "adresse", "ville", "code_postal", "pays",
        "date_debut", "date_fin", "nature", "id_etudiant", "id_enseignant",
    )  # fmt: skip
    return insert("LNM_stage", columns, rows)


def internship_cities() -> str:
    """Les coordonnées des villes de stage que la carte sait situer."""
    rows: list[list[SqlValue]] = [
        [city.name, city.country, *city.coordinates] for city in CITIES if city.coordinates
    ]
    return insert("LNM_city", ("name", "country", "latitude", "longitude"), rows)


def mobility_wishes(rng: random.Random, students: list[Student]) -> str:
    """Trois vœux d'universités partenaires distinctes par étudiant de 4e année."""
    rows: list[list[SqlValue]] = []
    for student in (s for s in students if s.cohort.year == MOBILITY_YEAR):
        ranks = rng.sample(range(PUBLIC_PARTNER_UNIVERSITIES), WISHES_PER_STUDENT)
        submitted = datetime.combine(SCHOOL_YEAR_START + timedelta(days=rng.randrange(60)), time(9))
        for priority, rank in enumerate(ranks, start=1):
            rows.append(
                [student.id, partner_university_id(rank), MOBILITY_SEMESTER, priority, submitted]
            )
    columns = (
        "id_etudiant", "id_partner_university", "id_semestre", "priority", "submission_date"
    )  # fmt: skip
    return insert("MOB_wish", columns, rows)


def lectures(teacher_count: int) -> str:
    """Des cours magistraux pour chaque module rattaché à une promo.

    Les triggers de la base en tirent les séquences, puis une séance par groupe promo.
    """
    teacher = Raw(f"1 + MOD(m.`id_module`, {teacher_count})")
    return (
        "INSERT INTO `MAQUETTE_module_sequencage` (`id_module`, `nombre`, `id_seance_type`, "
        "`id_groupe_type`, `duree_h`, `id_intervenant_principal`)\n"
        f"SELECT DISTINCT m.`id_module`, {LECTURES_PER_MODULE}, {LECTURE_SESSION_TYPE}, "
        f"{COHORT_GROUP_TYPE}, {LECTURE_HOURS}, {teacher}\n"
        "FROM `MAQUETTE_module` m\n"
        "JOIN `MAQUETTE_module_as_learning_unit` USING (`id_module`);\n"
    )


def session_day_offset(session_id: int) -> int:
    """Les jours entre la rentrée (un lundi) et la séance : un jour ouvré, week-end sauté."""
    school_day = session_id % SCHOOL_DAYS
    return school_day + WEEKEND_DAYS * (school_day // DAYS_PER_SCHOOL_WEEK)


def session_day_offset_sql(column: str) -> str:
    """Le même calcul que `session_day_offset`, écrit en SQL MySQL sur `column`."""
    school_day = f"MOD({column}, {SCHOOL_DAYS})"
    return f"({school_day} + {WEEKEND_DAYS} * ({school_day} DIV {DAYS_PER_SCHOOL_WEEK}))"


def session_schedule_and_absences(seed: int) -> str:
    """Une date pour chaque séance, puis quelques absences, tirées de la graine en SQL."""
    return (
        "UPDATE `CLASS_session` SET `schedule` = "
        f"TIMESTAMP('{SCHOOL_YEAR_START.isoformat()}', '{SESSION_HOUR.isoformat()}') "
        f"+ INTERVAL {session_day_offset_sql('`id_session`')} DAY;\n"
        "INSERT INTO `CLASS_absence` (`id_session`, `id_etudiant`)\n"
        "SELECT s.`id_session`, g.`id_etudiant`\n"
        "FROM `CLASS_session` s\n"
        "JOIN `LNM_etudiant_as_groupe` g USING (`id_groupe`)\n"
        f"WHERE MOD(s.`id_session` * 31 + g.`id_etudiant` * 17 + {seed}, {ABSENCE_ONE_IN}) = 0;\n"
    )


def module_responsables(teacher_count: int) -> str:
    """Attribue un responsable à chaque module qui n'en a pas encore dans le jeu public."""
    return (
        "UPDATE `MAQUETTE_module` "
        f"SET `id_responsable` = 1 + MOD(`id_module`, {teacher_count}) "
        "WHERE `id_responsable` IS NULL;\n"
    )


def evaluations(seed: int) -> str:
    """Notes classiques (/20) et évaluations APC (niveaux 1..3) pour les étudiants."""
    return (
        "INSERT IGNORE INTO `ETU_classical_evaluation` "
        "(`id_etudiant`, `id_evaluation_type`, `evaluation`, `date`, `id_module`)\n"
        "SELECT DISTINCT e.`id_etudiant`, 1,\n"
        f"       6 + MOD(e.`id_etudiant` * 7 + m.`id_module` * 13 + {seed}, 14) "
        "+ MOD(e.`id_etudiant` + m.`id_module`, 2) * 0.5,\n"
        f"       TIMESTAMP('{SCHOOL_YEAR_START.isoformat()}', '10:00:00') "
        "+ INTERVAL MOD(m.`id_module`, 60) DAY,\n"
        "       m.`id_module`\n"
        "FROM `LNM_etudiant` e\n"
        "JOIN `MAQUETTE_learning_unit` lu ON lu.`id_promo` = e.`id_promo`\n"
        "JOIN `MAQUETTE_module_as_learning_unit` mlu "
        "ON mlu.`id_learning_unit` = lu.`id_learning_unit`\n"
        "JOIN `MAQUETTE_module` m ON m.`id_module` = mlu.`id_module`;\n"
        "INSERT IGNORE INTO `ETU_competence_evaluation` "
        "(`id_etudiant`, `id_apprentissage_critique`, `id_evaluation_type`, "
        "`evaluation`, `date`)\n"
        "SELECT DISTINCT e.`id_etudiant`, acm.`id_apprentissage_critique`, 1,\n"
        f"       CAST(1 + MOD(e.`id_etudiant` + acm.`id_apprentissage_critique` + {seed}, 3) "
        "AS CHAR),\n"
        f"       TIMESTAMP('{SCHOOL_YEAR_START.isoformat()}', '14:00:00')\n"
        "FROM `LNM_etudiant` e\n"
        "JOIN `MAQUETTE_learning_unit` lu ON lu.`id_promo` = e.`id_promo`\n"
        "JOIN `MAQUETTE_module_as_learning_unit` mlu "
        "ON mlu.`id_learning_unit` = lu.`id_learning_unit`\n"
        "JOIN `APC_apprentissage_critique_as_module` acm ON acm.`id_module` = mlu.`id_module`;\n"
    )
