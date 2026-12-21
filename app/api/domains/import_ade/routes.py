"""Routes de l'import d'ADE : envoyer un instantané, consulter ce qui n'est pas reconnu."""

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query

from access_control.checker import check_route_access
from api.dependencies import get_connection, get_current_active_user
from core.clock import campus_now
from models.user import User

from .queries import ROUTE_SESSIONS, ROUTE_UNRECOGNIZED
from .report import unrecognized_report
from .schemas import AdeImportPayload, AdeImportResult, UnrecognizedReport
from .storage import Database
from .sync import apply_snapshot

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["administratif", "import"])

REPORT_DEFAULT_SIZE = 100
REPORT_MAX_SIZE = 500


@router.post(ROUTE_SESSIONS, summary="Importe l'instantané d'un agenda ADE")
def import_ade_sessions(
    payload: AdeImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> AdeImportResult:
    check_route_access("POST", ROUTE_SESSIONS, current_user)
    with get_connection() as conn:
        result = apply_snapshot(Database(current_user, conn), payload, campus_now())
    # Des nombres seulement : les textes d'ADE portent des noms d'enseignants.
    logger.info(
        "import_ade.completed",
        calendar=payload.calendar,
        user_id=current_user.id,
        **result.model_dump(),
    )
    return result


@router.get(ROUTE_UNRECOGNIZED, summary="Liste ce que l'import d'ADE n'a pas reconnu")
def get_unrecognized(
    current_user: Annotated[User, Depends(get_current_active_user)],
    limit: Annotated[int, Query(ge=1, le=REPORT_MAX_SIZE)] = REPORT_DEFAULT_SIZE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> UnrecognizedReport:
    check_route_access("GET", ROUTE_UNRECOGNIZED, current_user)
    with get_connection() as conn:
        return unrecognized_report(Database(current_user, conn), limit, offset)
