from fastapi import APIRouter

from user.LNM_university import (
    catalog,
    catalog_admin,
    wishes,
    wishes_manage,
    wishes_submission,
    assignments,
    campaign,
    exports_wishes,
    exports_status,
    exports_places,
    exports_diagnostics,
)
from user.LNM_university.schemas import (
    UniversityPlacePayload,
    UniversityAdminPayload,
    DoublantScore,
    CampaignLaunchRequestPayload,
    UpdateAssignmentStatusPayload,
    StudentDecisionPayload,
)
from user.LNM_university.catalog import (
    list_universities,
    list_universities_etudiant,
    list_university_catalog_ri,
)
from user.LNM_university.catalog_admin import (
    _sync_university_places,
    create_university_ri,
    update_university_ri,
)
from user.LNM_university.wishes import (
    get_campaign_status,
    list_university_wishes_etudiant,
    add_university_to_wishes,
)
from user.LNM_university.wishes_manage import (
    delete_university_from_wishes,
    move_university_wish,
)
from user.LNM_university.wishes_submission import (
    submit_university_wishes,
    force_submit_wishes,
    list_all_wishes_ri,
    get_submitted_students,
    reset_student_wishes,
)
from user.LNM_university.assignments import (
    get_assigned_students,
    update_assignment_status,
    sync_db_remaining_places,
    get_student_assignment,
    submit_student_decision,
)
from user.LNM_university.campaign import (
    get_mobility_diagnostics,
    close_assignment_phase,
    launch_mobility_campaign,
    verify_doublant,
)
from user.LNM_university.exports_wishes import (
    export_admin_wishes,
    export_admin_assignments,
)
from user.LNM_university.exports_status import (
    export_assigned_students_status,
    export_unassigned_students,
)
from user.LNM_university.exports_places import (
    export_admin_places,
)
from user.LNM_university.exports_diagnostics import (
    export_mobility_diagnostics,
)

router = APIRouter()
router.include_router(catalog.router)
router.include_router(catalog_admin.router)
router.include_router(wishes.router)
router.include_router(wishes_manage.router)
router.include_router(wishes_submission.router)
router.include_router(assignments.router)
router.include_router(campaign.router)
router.include_router(exports_wishes.router)
router.include_router(exports_status.router)
router.include_router(exports_places.router)
router.include_router(exports_diagnostics.router)
