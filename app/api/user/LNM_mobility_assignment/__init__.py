from fastapi import APIRouter

from user.LNM_mobility_assignment import (
    assignment_routes,
    quotas_routes,
)
from user.LNM_mobility_assignment.schemas import (
    MobilityQuota,
    AssignmentRunPayload,
    MobilityQuotasUpdatePayload,
)
from user.LNM_mobility_assignment.queries import (
    get_eligible_students,
    get_mobility_quotas_from_db,
    sort_students_by_z_score,
    get_student_wishes,
    get_available_places,
    save_assignments,
)
from user.LNM_mobility_assignment.algorithm import (
    run_round_robin_assignment,
)
from user.LNM_mobility_assignment.assignment_routes import (
    assignment_progress,
    get_assignment_status,
    execute_assignment_task,
    run_mobility_assignment,
)
from user.LNM_mobility_assignment.quotas_routes import (
    get_mobility_quotas,
    save_mobility_quotas,
    get_student_quota,
)

router = APIRouter()
router.include_router(assignment_routes.router)
router.include_router(quotas_routes.router)
