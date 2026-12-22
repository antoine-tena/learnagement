"""Routes d'exécution et de suivi de l'algorithme d'affectation mobilité."""

from functools import partial
from typing import Annotated

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from access_control.checker import check_route_access
from api.dependencies import get_current_active_user
from models.user import User

from . import run_store
from ._db import get_connection
from .algorithm import run_round_robin_assignment
from .queries import (
    get_available_places,
    get_eligible_students,
    get_mobility_quotas_from_db,
    get_student_wishes,
    save_assignments,
    sort_students_by_z_score,
)
from .run_errors import RunAbandonedError, RunAlreadyActiveError
from .run_heartbeat import keep_run_alive
from .schemas import AssignmentRunPayload, AssignmentRunStatus

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/university/admin/assignment/status",
    tags=["admin", "mobility"],
    summary="Get assignment progress",
    response_model=AssignmentRunStatus,
)
def get_assignment_status(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> AssignmentRunStatus:
    check_route_access("GET", "/university/admin/assignment/status", current_user)
    return AssignmentRunStatus.from_row(run_store.read_latest_run(current_user))


def _compute_and_save(run_id: int, payload: AssignmentRunPayload, current_user: User) -> None:
    record_step = partial(run_store.record_progress, current_user, run_id)
    record_step(10, "Étape 1 : Récupération des étudiants éligibles...")
    students = get_eligible_students(current_user=current_user)
    record_step(30, "Étape 2 : Tri des étudiants...")
    sorted_students = sort_students_by_z_score(students)
    record_step(50, "Étape 3 : Récupération des vœux et places disponibles...")
    wishes = get_student_wishes(current_user)
    places = get_available_places(current_user)

    record_step(70, "Étape 4 : Affectation des étudiants, un par un, par rang...")
    # Les quotas enregistrés pour l'année, sinon ceux envoyés au lancement.
    quotas_from_db = get_mobility_quotas_from_db(payload.annee_scolaire, current_user)
    active_quotas = quotas_from_db if quotas_from_db else payload.mobility_quotas
    outcome = run_round_robin_assignment(sorted_students, wishes, places, active_quotas)

    record_step(90, "Étape 5 : Sauvegarde des affectations...")
    # Une seule transaction : les affectations et le succès du lancement, ou rien.
    with get_connection() as conn:
        save_assignments(outcome["assignments"], outcome["final_places"], current_user, conn)
        # Retenu au dernier moment, le battement continue pendant la sauvegarde ; un lancement
        # abandonné entre-temps annule la transaction entière.
        run_store.hold_run(current_user, run_id, conn)
        counts = (len(students), len(outcome["assignments"]))
        run_store.mark_succeeded(current_user, run_id, counts, conn)


def execute_assignment_task(run_id: int, payload: AssignmentRunPayload, current_user: User) -> None:
    try:
        with keep_run_alive(current_user, run_id):
            _compute_and_save(run_id, payload, current_user)
    except RunAbandonedError:
        logger.warning("mobility.assignment_abandoned", run_id=run_id)
    except Exception:
        logger.exception("mobility.assignment_failed", run_id=run_id)
        run_store.mark_failed(current_user, run_id)


@router.post(
    "/university/admin/assignment/run",
    tags=["admin", "mobility"],
    summary="Run assignment algorithm",
    description="Lancer l'algorithme d'affectation automatique pour la mobilité internationale",
    response_model=None,
)
def run_mobility_assignment(
    payload: AssignmentRunPayload,
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    """
    Route principale de l'algorithme (asynchrone).
    Seuls les administrateurs RI pourront lancer cette route.
    """
    check_route_access("POST", "/university/admin/assignment/run", current_user)
    try:
        run_id = run_store.create_run(current_user, payload)
    except RunAlreadyActiveError as error:
        raise HTTPException(status_code=409, detail="Une affectation est déjà en cours.") from error

    background_tasks.add_task(execute_assignment_task, run_id, payload, current_user)
    return {"message": "Algorithme d'affectation démarré en arrière-plan."}
