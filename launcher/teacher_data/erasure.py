"""Retire les liens et les lignes d'un enseignant, et retient les séances à ne plus lui relier."""

import logging

from launcher import db_client
from launcher.teacher_data.export import find_teacher, lines_naming, linked_sessions
from launcher.teacher_data.schemas import Erasure

logger = logging.getLogger(__name__)


def plan_erasure(teacher_id: int) -> Erasure:
    teacher = find_teacher(teacher_id)
    return Erasure(
        teacher,
        [session_id for session_id, _ in linked_sessions(teacher.id)],
        [key for key, _ in lines_naming(teacher)],
    )


def _erasure_script(erasure: Erasure) -> str:
    teacher_id = int(erasure.teacher.id)
    sessions = ", ".join(str(session_id) for session_id in erasure.session_ids)
    statements = [
        "START TRANSACTION;",
        "INSERT INTO EXT_seance_planned_erased_enseignant (id_seance_planned, id_enseignant) "
        f"SELECT id_seance_planned, {teacher_id} FROM EXT_seance_planned "
        f"WHERE id_seance_planned IN ({sessions}) AND id_seance_planned NOT IN "
        "(SELECT id_seance_planned FROM EXT_seance_planned_erased_enseignant "
        f"WHERE id_enseignant = {teacher_id});",
        "DELETE FROM EXT_seance_planned_as_enseignant "
        f"WHERE id_enseignant = {teacher_id} AND id_seance_planned IN ({sessions});",
    ]
    if erasure.lines:
        keys = " OR ".join(
            f"(id_seance_planned = {session_id} AND line_number = {line_number})"
            for session_id, line_number in erasure.lines
        )
        statements.append(f"DELETE FROM EXT_seance_planned_unrecognized WHERE {keys};")
    return "\n".join([*statements, "COMMIT;", ""])


def erase_teacher_data(erasure: Erasure) -> None:
    """En une transaction ; seuls des nombres et l'identifiant sont journalisés."""
    if not erasure.session_ids:
        return
    db_client.execute_sql(_erasure_script(erasure))
    logger.info(
        "Effacement enseignant %d : %d lien(s), %d ligne(s)",
        erasure.teacher.id,
        len(erasure.linked_session_ids),
        len(erasure.lines),
    )
