"""Routes étudiant : suppression et réordonnancement des vœux de mobilité."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.engine import Connection

from api.dependencies import get_current_active_user
from db.connection import get_connection
from models.request import SQLRequest
from models.user import User

from ._db import db_request
from .wish_phase import ensure_wishes_open

router = APIRouter()

_VALID_DIRECTIONS = frozenset({"up", "down"})
_OWNER_STUDENT_RULE = {
    "roles": [],
    "owner": {"role": "etudiant", "id": "id_etudiant"},
}

_SELECT_WISH_QUERY = """
    SELECT priority, submission_date
    FROM MOB_wish
    WHERE id_etudiant = :id_etudiant
      AND id_partner_university = :id_partner_university
      AND id_semestre = :id_semestre
"""

_DELETE_WISH_QUERY = """
    DELETE FROM MOB_wish
    WHERE id_etudiant = :id_etudiant
      AND id_partner_university = :id_partner_university
      AND id_semestre = :id_semestre
"""

_SHIFT_PRIORITIES_QUERY = """
    UPDATE MOB_wish
    SET priority = priority - 1
    WHERE id_etudiant = :id_etudiant
      AND priority > :removed_priority
"""

_SELECT_WISH_BY_PRIORITY_QUERY = """
    SELECT id_partner_university, id_semestre
    FROM MOB_wish
    WHERE id_etudiant = :id_etudiant
      AND priority = :target_priority
"""

_SET_TEMP_PRIORITY_QUERY = """
    UPDATE MOB_wish
    SET priority = 0
    WHERE id_etudiant = :id_etudiant
      AND id_partner_university = :current_id_partner_university
      AND id_semestre = :id_semestre
"""

_UPDATE_TARGET_PRIORITY_QUERY = """
    UPDATE MOB_wish
    SET priority = :current_priority
    WHERE id_etudiant = :id_etudiant
      AND id_partner_university = :target_id_partner_university
      AND id_semestre = :target_id_semestre
"""

_FINALIZE_MOVED_PRIORITY_QUERY = """
    UPDATE MOB_wish
    SET priority = :target_priority
    WHERE id_etudiant = :id_etudiant
      AND id_partner_university = :current_id_partner_university
      AND id_semestre = :id_semestre
      AND priority = 0
"""


def _load_editable_wish_priority(
    current_user: User,
    conn: Connection,
    id_etudiant: int,
    id_partner_university: int,
    id_semestre: int,
) -> int:
    rows = db_request(
        current_user,
        SQLRequest(
            request=_SELECT_WISH_QUERY,
            params={
                "id_etudiant": id_etudiant,
                "id_partner_university": id_partner_university,
                "id_semestre": id_semestre,
            },
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
        conn=conn,
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Voeu introuvable.")
    if rows[0].get("submission_date") is not None:
        raise HTTPException(
            status_code=400,
            detail="Vos voeux ont déjà été soumis et ne peuvent plus être modifiés.",
        )
    return int(rows[0]["priority"])


def _swap_wish_priorities(
    current_user: User,
    conn: Connection,
    id_etudiant: int,
    current_wish: tuple[int, int],
    target_wish: tuple[int, int],
    priorities: tuple[int, int],
) -> None:
    current_univ, current_sem = current_wish
    target_univ, target_sem = target_wish
    current_priority, target_priority = priorities

    db_request(
        current_user,
        SQLRequest(
            request=_SET_TEMP_PRIORITY_QUERY,
            params={
                "id_etudiant": id_etudiant,
                "current_id_partner_university": current_univ,
                "id_semestre": current_sem,
            },
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
        conn=conn,
    )
    db_request(
        current_user,
        SQLRequest(
            request=_UPDATE_TARGET_PRIORITY_QUERY,
            params={
                "id_etudiant": id_etudiant,
                "target_id_partner_university": target_univ,
                "target_id_semestre": target_sem,
                "current_priority": current_priority,
            },
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
        conn=conn,
    )
    db_request(
        current_user,
        SQLRequest(
            request=_FINALIZE_MOVED_PRIORITY_QUERY,
            params={
                "id_etudiant": id_etudiant,
                "current_id_partner_university": current_univ,
                "id_semestre": current_sem,
                "target_priority": target_priority,
            },
            allowedRolesRequester=_OWNER_STUDENT_RULE,
        ),
        conn=conn,
    )


@router.delete(
    "/university/etudiant/{id_etudiant:int}/wish/{id_partner_university:int}/semestre/{id_semestre:int}",
    tags=["mobility"],
    summary="Delete university from wishes",
    description="Delete a partner university from the student's mobility wishes",
    response_model=None,
)
def delete_university_from_wishes(
    id_etudiant: int,
    id_partner_university: int,
    id_semestre: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    if current_user.id != id_etudiant:
        raise HTTPException(status_code=403, detail="Unauthorized access")
    with get_connection() as conn:
        ensure_wishes_open(current_user, conn, id_etudiant)
        removed_priority = _load_editable_wish_priority(
            current_user, conn, id_etudiant, id_partner_university, id_semestre
        )
        db_request(
            current_user,
            SQLRequest(
                request=_DELETE_WISH_QUERY,
                params={
                    "id_etudiant": id_etudiant,
                    "id_partner_university": id_partner_university,
                    "id_semestre": id_semestre,
                },
                allowedRolesRequester=_OWNER_STUDENT_RULE,
            ),
            conn=conn,
        )
        db_request(
            current_user,
            SQLRequest(
                request=_SHIFT_PRIORITIES_QUERY,
                params={"id_etudiant": id_etudiant, "removed_priority": removed_priority},
                allowedRolesRequester=_OWNER_STUDENT_RULE,
            ),
            conn=conn,
        )
    return {"message": "Voeu supprime."}


@router.post(
    "/university/etudiant/{id_etudiant:int}/wish/{id_partner_university:int}/semestre/{id_semestre:int}/move/{direction}",
    tags=["mobility"],
    summary="Move university wish",
    description="Move a wish up or down in the student's priority list",
    response_model=None,
)
def move_university_wish(
    id_etudiant: int,
    id_partner_university: int,
    id_semestre: int,
    direction: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    if direction not in _VALID_DIRECTIONS:
        raise HTTPException(status_code=400, detail="Direction invalide. Utilisez 'up' ou 'down'.")

    with get_connection() as conn:
        ensure_wishes_open(current_user, conn, id_etudiant)
        current_priority = _load_editable_wish_priority(
            current_user, conn, id_etudiant, id_partner_university, id_semestre
        )
        target_priority = current_priority - 1 if direction == "up" else current_priority + 1
        target_rows = db_request(
            current_user,
            SQLRequest(
                request=_SELECT_WISH_BY_PRIORITY_QUERY,
                params={"id_etudiant": id_etudiant, "target_priority": target_priority},
                allowedRolesRequester=_OWNER_STUDENT_RULE,
            ),
            conn=conn,
        )
        if not target_rows:
            raise HTTPException(status_code=400, detail="Impossible de deplacer ce voeu plus loin.")
        target_wish = (
            int(target_rows[0]["id_partner_university"]),
            int(target_rows[0]["id_semestre"]),
        )
        _swap_wish_priorities(
            current_user,
            conn,
            id_etudiant,
            (id_partner_university, id_semestre),
            target_wish,
            (current_priority, target_priority),
        )
    return {"message": "Voeu deplace.", "direction": direction}
