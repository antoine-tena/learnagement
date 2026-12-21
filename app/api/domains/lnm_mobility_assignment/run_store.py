"""Les lancements de l'affectation dans MOB_assignment_run : un seul en cours, garanti par la base.

L'index unique sur `running_lock` refuse un second lancement, quel que soit le processus. Un
processus tué ne rend pas ce verrou : un lancement sans battement depuis
ASSIGNMENT_RUN_STALE_SECONDS est tenu pour mort, et le lancement suivant l'abandonne.
"""

from typing import Any

from fastapi import HTTPException
from sqlalchemy import Connection
from sqlalchemy.exc import IntegrityError

from api.dependencies import Rows
from core.sql import row_lock_clause, utc_timestamp
from models.request import SQLRequest
from models.user import User

from ._db import db_request, get_connection
from .run_errors import RunAbandonedError, RunAlreadyActiveError
from .schemas import AssignmentRunPayload

ASSIGNMENT_RUN_ROLES = ["relations_internationales"]
ASSIGNMENT_RUN_STALE_SECONDS = 60

_INSERT_RUN_QUERY = """
    INSERT INTO MOB_assignment_run
        (requested_by, parameters, state, running_lock, step, started_at, heartbeat_at)
    VALUES (:requested_by, :parameters, 'running', 1, 'Démarrage...', :now, :now)
"""
_RUNNING_ID_QUERY = "SELECT id_assignment_run FROM MOB_assignment_run WHERE running_lock = 1"
_ABANDON_QUERY = """
    UPDATE MOB_assignment_run
    SET state = 'abandoned', running_lock = NULL, error_code = 'interrupted', finished_at = :now
    WHERE running_lock = 1 AND heartbeat_at < :stale_before
"""
_PROGRESS_QUERY = """
    UPDATE MOB_assignment_run SET progress = :progress, step = :step, heartbeat_at = :now
    WHERE id_assignment_run = :run_id AND running_lock = 1
"""
_HEARTBEAT_QUERY = """
    UPDATE MOB_assignment_run SET heartbeat_at = :now
    WHERE id_assignment_run = :run_id AND running_lock = 1
"""
_HOLD_QUERY = """
    SELECT id_assignment_run FROM MOB_assignment_run
    WHERE id_assignment_run = :run_id AND running_lock = 1
"""
_SUCCESS_QUERY = """
    UPDATE MOB_assignment_run
    SET state = 'succeeded', running_lock = NULL, progress = 100, step = 'Terminé !',
        eligible_count = :eligible_count, assigned_count = :assigned_count, finished_at = :now
    WHERE id_assignment_run = :run_id AND running_lock = 1
"""
_FAILURE_QUERY = """
    UPDATE MOB_assignment_run
    SET state = 'failed', running_lock = NULL, error_code = 'internal', finished_at = :now
    WHERE id_assignment_run = :run_id AND running_lock = 1
"""
_LATEST_RUN_QUERY = """
    SELECT id_assignment_run, requested_by, parameters, state, progress, step, eligible_count,
        assigned_count, error_code, started_at, finished_at,
        CASE WHEN running_lock = 1 AND heartbeat_at < :stale_before THEN 1 ELSE 0
            END AS "is_stale"
    FROM MOB_assignment_run
    ORDER BY id_assignment_run DESC
    LIMIT 1
"""


def _query(
    current_user: User,
    sql: str,
    params: dict[str, Any] | None = None,
    conn: Connection | None = None,
) -> Rows:
    request = SQLRequest(request=sql, params=params, allowedRolesRequester=ASSIGNMENT_RUN_ROLES)
    return db_request(current_user, request, conn=conn)


def create_run(current_user: User, payload: AssignmentRunPayload) -> int:
    """Ouvre un lancement et rend son numéro ; RunAlreadyActiveError s'il y en a un en cours."""
    stale_before = utc_timestamp(ASSIGNMENT_RUN_STALE_SECONDS)
    _query(current_user, _ABANDON_QUERY, {"now": utc_timestamp(), "stale_before": stale_before})
    if _query(current_user, _RUNNING_ID_QUERY):
        raise RunAlreadyActiveError
    params = {
        "requested_by": current_user.id,
        "parameters": payload.model_dump_json(),
        "now": utc_timestamp(),
    }
    try:
        with get_connection() as conn:
            _query(current_user, _INSERT_RUN_QUERY, params, conn)
            return int(_query(current_user, _RUNNING_ID_QUERY, conn=conn)[0]["id_assignment_run"])
    except HTTPException as error:
        # Deux lancements partis en même temps : l'index unique a tranché.
        if isinstance(error.__cause__, IntegrityError):
            raise RunAlreadyActiveError from error
        raise


def record_progress(current_user: User, run_id: int, progress: int, step: str) -> None:
    params = {"run_id": run_id, "progress": progress, "step": step, "now": utc_timestamp()}
    _query(current_user, _PROGRESS_QUERY, params)


def touch_run(current_user: User, run_id: int) -> None:
    _query(current_user, _HEARTBEAT_QUERY, {"run_id": run_id, "now": utc_timestamp()})


def hold_run(current_user: User, run_id: int, conn: Connection) -> None:
    """Retient le lancement jusqu'à la fin de la transaction ; RunAbandonedError s'il est abandonné.

    Une fois retenu, nul ne peut plus l'abandonner avant la validation.
    """
    if not _query(current_user, _HOLD_QUERY + row_lock_clause(conn), {"run_id": run_id}, conn):
        raise RunAbandonedError


def mark_succeeded(
    current_user: User, run_id: int, counts: tuple[int, int], conn: Connection
) -> None:
    """`counts` : étudiants éligibles, puis affectés."""
    params = {
        "run_id": run_id,
        "eligible_count": counts[0],
        "assigned_count": counts[1],
        "now": utc_timestamp(),
    }
    _query(current_user, _SUCCESS_QUERY, params, conn)


def mark_failed(current_user: User, run_id: int) -> None:
    _query(current_user, _FAILURE_QUERY, {"run_id": run_id, "now": utc_timestamp()})


def read_latest_run(current_user: User) -> dict[str, Any] | None:
    stale_before = utc_timestamp(ASSIGNMENT_RUN_STALE_SECONDS)
    rows = _query(current_user, _LATEST_RUN_QUERY, {"stale_before": stale_before})
    return rows[0] if rows else None
