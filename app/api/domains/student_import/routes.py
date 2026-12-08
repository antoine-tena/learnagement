from typing import Annotated, Any

from fastapi import APIRouter, Depends

from api.dependencies import get_current_active_user
from models.user import User

from .schemas import StudentIn, StudentsImportPayload
from .service import envelope, run_import

router = APIRouter()


@router.post(
    "/admin/etudiants/",
    tags=["administratif", "student"],
    summary="Create one student",
    description="Create one student and assign it to a promo (id_promo or promo name). "
    "A rejected student is described in data.errors (data.committed = false).",
    response_model=None,
)
def create_etudiant(
    student: StudentIn,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    payload = StudentsImportPayload(etudiants=[student])
    return envelope(run_import(payload, current_user))


@router.post(
    "/admin/etudiants/import",
    tags=["administratif", "student"],
    summary="Import students from standardized JSON",
    description="Create several students and assign them to a promo. All or nothing: "
    "any error in data.errors means nothing was written (data.committed = false). "
    "dry_run=true validates only.",
    response_model=None,
)
def import_etudiants(
    payload: StudentsImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return envelope(run_import(payload, current_user))
