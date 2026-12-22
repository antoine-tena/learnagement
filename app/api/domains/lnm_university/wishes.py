"""Routes étudiant : statut de campagne et gestion des vœux de mobilité."""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.engine import Connection

from api.dependencies import Rows, get_current_active_user
from db.connection import get_connection
from models.request import SQLRequest
from models.user import User

from ._db import db_request
from .unassigned import is_unassigned_student
from .wish_phase import ensure_wishes_open, is_wish_phase_closed

router = APIRouter()

DEFAULT_MOBILITY_SEMESTER = 8
MAX_MOBILITY_WISHES = 5

_OWNER_STUDENT_RULE = {
    "roles": [],
    "owner": {"role": "etudiant", "id": "id_etudiant"},
}

_CAMPAIGN_STATUS_QUERY = """
    SELECT mobility_z_score
    FROM LNM_etudiant
    WHERE id_etudiant = :id_etudiant
"""

_LIST_WISHES_QUERY = """
    SELECT w.priority, w.submission_date, w.id_semestre, u.*
    FROM MOB_wish w
    JOIN MOB_partner_university u
        ON u.id_partner_university = w.id_partner_university
    WHERE w.id_etudiant = :id_etudiant
    ORDER BY w.priority ASC
"""

_WISHES_SUMMARY_QUERY = """
    SELECT
        COUNT(*) AS "wishes_count",
        COALESCE(MAX(priority), 0) AS "max_priority",
        COALESCE(SUM(CASE WHEN id_partner_university = :id_partner_university
            AND id_semestre = :id_semestre THEN 1 ELSE 0
            END), 0) AS "already_exists",
        MAX(CASE WHEN submission_date IS NOT NULL THEN 1 ELSE 0
            END) AS "is_submitted"
    FROM MOB_wish
    WHERE id_etudiant = :id_etudiant
"""

_INSERT_WISH_QUERY = """
    INSERT INTO MOB_wish (id_etudiant, id_partner_university, priority, id_semestre)
    VALUES (:id_etudiant, :id_partner_university, :priority, :id_semestre)
"""


def _ensure_campaign_open(current_user: User, conn: Connection, id_etudiant: int) -> None:
    student_data = db_request(
        current_user,
        SQLRequest(
            request=_CAMPAIGN_STATUS_QUERY,
            params={"id_etudiant": id_etudiant},
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
        conn=conn,
    )
    if not student_data or student_data[0].get("mobility_z_score") is None:
        raise HTTPException(
            status_code=403,
            detail=(
                "La campagne de mobilité n'est pas encore ouverte. Vous ne pouvez pas ajouter "
                "de vœux."
            ),
        )


def _compute_next_wish_priority(
    current_user: User,
    conn: Connection,
    id_etudiant: int,
    id_partner_university: int,
    id_semestre: int,
) -> int:
    rows = db_request(
        current_user,
        SQLRequest(
            request=_WISHES_SUMMARY_QUERY,
            params={
                "id_etudiant": id_etudiant,
                "id_partner_university": id_partner_university,
                "id_semestre": id_semestre,
            },
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
        conn=conn,
    )
    summary = rows[0] if rows else {}
    if int(summary.get("is_submitted") or 0) > 0:
        raise HTTPException(
            status_code=400,
            detail="Vos voeux ont déjà été soumis et ne peuvent plus être modifiés.",
        )
    if int(summary.get("wishes_count") or 0) >= MAX_MOBILITY_WISHES:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas ajouter plus de 5 voeux.")
    if int(summary.get("already_exists") or 0) > 0:
        raise HTTPException(
            status_code=400, detail="Cette universite est deja dans vos voeux pour ce semestre."
        )
    return int(summary.get("max_priority") or 0) + 1


@router.get(
    "/university/etudiant/{id_etudiant:int}/campaign-status",
    tags=["mobility"],
    summary="Statut de la campagne pour l'étudiant",
    description="Indique si la campagne de mobilité est ouverte pour cet étudiant",
    response_model=None,
)
def get_campaign_status(
    id_etudiant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    result = db_request(
        current_user,
        SQLRequest(
            request=_CAMPAIGN_STATUS_QUERY,
            params={"id_etudiant": id_etudiant},
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
    )
    is_launched = bool(result and result[0].get("mobility_z_score") is not None)
    owner_params = {"id_etudiant": id_etudiant}
    is_closed = is_wish_phase_closed(current_user, _OWNER_STUDENT_RULE, owner_params)
    # Rien n'est publié tant que la saisie reste ouverte.
    is_unassigned = is_closed and is_unassigned_student(
        current_user, _OWNER_STUDENT_RULE, owner_params
    )
    return {
        "is_open": is_launched and not is_closed,
        "is_closed": is_closed,
        "is_unassigned": is_unassigned,
    }


@router.get(
    "/university/etudiant/{id_etudiant:int}/wishes",
    tags=["mobility"],
    summary="Wishes for student",
    description="Return the student's current mobility wishes",
    response_model=None,
)
def list_university_wishes_etudiant(
    id_etudiant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    if current_user.id != id_etudiant:
        raise HTTPException(status_code=403, detail="Unauthorized access")
    return db_request(
        current_user,
        SQLRequest(
            request=_LIST_WISHES_QUERY,
            params={"id_etudiant": id_etudiant},
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
    )


@router.post(
    "/university/etudiant/{id_etudiant:int}/wish/{id_partner_university:int}",
    tags=["mobility"],
    summary="Add university to wishes",
    description="Add a partner university to the student's mobility wishes",
    response_model=None,
)
def add_university_to_wishes(
    id_etudiant: int,
    id_partner_university: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    payload: Annotated[dict | None, Body()] = None,
) -> Rows:
    if current_user.id != id_etudiant:
        raise HTTPException(status_code=403, detail="Unauthorized access")
    id_semestre = (
        payload.get("id_semestre", DEFAULT_MOBILITY_SEMESTER)
        if payload
        else DEFAULT_MOBILITY_SEMESTER
    )
    with get_connection() as conn:
        ensure_wishes_open(current_user, conn, id_etudiant)
        _ensure_campaign_open(current_user, conn, id_etudiant)
        next_priority = _compute_next_wish_priority(
            current_user, conn, id_etudiant, id_partner_university, id_semestre
        )
        return db_request(
            current_user,
            SQLRequest(
                request=_INSERT_WISH_QUERY,
                params={
                    "id_etudiant": id_etudiant,
                    "id_partner_university": id_partner_university,
                    "priority": next_priority,
                    "id_semestre": id_semestre,
                },
                allowedRolesRequester=_OWNER_STUDENT_RULE,
            ),
            conn=conn,
        )
