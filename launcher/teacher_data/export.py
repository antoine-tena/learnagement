"""Ce que la base garde d'un enseignant à partir d'ADE, lu et mis en JSON."""

from typing import Any

from launcher import db_client
from launcher.teacher_data.schemas import Teacher

# Le texte libre est la dernière colonne : une tabulation qu'il porterait ne décale rien.
SEPARATOR = "\t"
SQL_NULLS = ("", "NULL")


def find_teacher(teacher_id: int) -> Teacher:
    rows = db_client.query_rows(
        f"SELECT nom, prenom FROM LNM_enseignant WHERE id_enseignant = {int(teacher_id)}"
    )
    if not rows:
        raise LookupError(f"Enseignant {int(teacher_id)} introuvable")
    return Teacher(int(teacher_id), rows[0][0], rows[0][1])


def linked_sessions(teacher_id: int) -> list[tuple[int, dict[str, Any]]]:
    rows = db_client.query_rows(f"""
        SELECT s.id_seance_planned, s.ical_uid, s.date, s.end_date, s.cancelled_at, s.summary
        FROM EXT_seance_planned s
        JOIN EXT_seance_planned_as_enseignant l ON l.id_seance_planned = s.id_seance_planned
        WHERE l.id_enseignant = {int(teacher_id)}
        ORDER BY s.date, s.ical_uid
    """)
    return [
        (
            int(session_id),
            {
                "uid": uid,
                "start": _instant(start),
                "end": _instant(end),
                "cancelled_at": _instant(cancelled_at),
                "summary": SEPARATOR.join(summary),
            },
        )
        for session_id, uid, start, end, cancelled_at, *summary in rows
    ]


def lines_naming(teacher: Teacher) -> list[tuple[tuple[int, int], dict[str, str]]]:
    """Les lignes non reconnues qui écrivent son nom, avec leur clé (séance, numéro)."""
    rows = db_client.query_rows("""
        SELECT u.id_seance_planned, u.line_number, s.ical_uid, u.element, u.reason, u.raw_text
        FROM EXT_seance_planned_unrecognized u
        JOIN EXT_seance_planned s ON s.id_seance_planned = u.id_seance_planned
        WHERE u.raw_text <> ''
        ORDER BY s.date, s.ical_uid, u.line_number
    """)
    return [
        (
            (int(session_id), int(line_number)),
            {"uid": uid, "element": element, "reason": reason, "raw_text": SEPARATOR.join(text)},
        )
        for session_id, line_number, uid, element, reason, *text in rows
        if teacher.is_named_in(SEPARATOR.join(text))
    ]


def _instant(value: str) -> str | None:
    """Les instants sont gardés en UTC sans fuseau."""
    return None if value in SQL_NULLS else f"{value.replace(' ', 'T')}Z"


def _erased_uids(teacher_id: int) -> list[str]:
    rows = db_client.query_rows(f"""
        SELECT s.ical_uid
        FROM EXT_seance_planned_erased_enseignant e
        JOIN EXT_seance_planned s ON s.id_seance_planned = e.id_seance_planned
        WHERE e.id_enseignant = {int(teacher_id)}
        ORDER BY s.ical_uid
    """)
    return [row[0] for row in rows]


def export_teacher_data(teacher_id: int) -> dict[str, Any]:
    teacher = find_teacher(teacher_id)
    return {
        "teacher": {
            "id_enseignant": teacher.id,
            "nom": teacher.last_name,
            "prenom": teacher.first_name,
        },
        "planned_sessions": [session for _, session in linked_sessions(teacher.id)],
        "unrecognized_lines": [line for _, line in lines_naming(teacher)],
        "erased_session_uids": _erased_uids(teacher.id),
    }
