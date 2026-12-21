"""Routes admin de campagne de mobilité : diagnostics, lancement et doublants."""

import statistics
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.engine import Connection

from api.dependencies import get_current_active_user
from db.connection import get_connection
from models.request import SQLRequest
from models.user import User

from ._db import db_request
from .assignments import sync_db_remaining_places
from .schemas import CampaignLaunchRequestPayload, DoublantScore
from .wish_phase import reopen_wishes

router = APIRouter()

_RI_ROLES = ["relations_internationales"]
_FOURTH_YEAR = 4
_Z_SCORE_PRECISION = 4
_EMPTY_SUBMISSION_MARKERS = frozenset(
    {"", "none", "null", "0000-00-00 00:00:00", "0000-00-00", "0"}
)

_DIAGNOSTICS_QUERY = """
    SELECT
        e.id_etudiant,
        e.mobility_completed,
        (SELECT COUNT(w.id_partner_university) FROM MOB_wish w
            WHERE w.id_etudiant = e.id_etudiant) AS "wish_count",
        (SELECT MAX(w.submission_date) FROM MOB_wish w
            WHERE w.id_etudiant = e.id_etudiant) AS "last_submission_date"
    FROM LNM_etudiant e
    JOIN LNM_promo p ON e.id_promo = p.id_promo
    WHERE p.annee = 4
"""

_FOURTH_YEAR_STUDENTS_QUERY = """
    SELECT e.id_etudiant, e.mobility_note, p.id_filiere
    FROM LNM_etudiant e
    JOIN LNM_promo p ON e.id_promo = p.id_promo
    WHERE p.annee = 4
"""

_UPDATE_Z_SCORE_QUERY = "UPDATE LNM_etudiant SET mobility_z_score = :z WHERE id_etudiant = :id"

_VERIFY_DOUBLANT_QUERY = """
    SELECT e.id_etudiant, e.nom, e.prenom, f.nom_filiere, p.annee
    FROM LNM_etudiant e
    JOIN LNM_promo p ON e.id_promo = p.id_promo
    JOIN LNM_filiere f ON p.id_filiere = f.id_filiere
    WHERE e.id_etudiant = :id
"""


def _summarize_diagnostics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    validated_mobility = 0
    remaining_students = 0
    wishes_submitted = 0
    wishes_in_progress = 0
    retardataires = 0
    wishes_distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}

    for row in rows:
        if row.get("mobility_completed") == 1:
            validated_mobility += 1
        else:
            remaining_students += 1
        wish_count = row.get("wish_count", 0)
        if wish_count == 0:
            retardataires += 1
            continue
        last_sub = row.get("last_submission_date")
        last_sub_str = str(last_sub).strip().lower() if last_sub is not None else ""
        if last_sub_str not in _EMPTY_SUBMISSION_MARKERS:
            wishes_submitted += 1
        else:
            wishes_in_progress += 1
        w_key = str(min(wish_count, 5))
        wishes_distribution[w_key] = wishes_distribution.get(w_key, 0) + 1

    return {
        "validated_mobility": validated_mobility,
        "remaining_students": remaining_students,
        "wishes_submitted": wishes_submitted,
        "wishes_in_progress": wishes_in_progress,
        "retardataires": retardataires,
        "wishes_distribution": wishes_distribution,
    }


def _apply_doublant_override(current_user: User, conn: Connection, doublant: DoublantScore) -> None:
    params_id = {"id": doublant.id_etudiant}
    for query in (
        "DELETE FROM MOB_assignment WHERE id_etudiant = :id",
        "DELETE FROM MOB_wish WHERE id_etudiant = :id",
    ):
        db_request(
            current_user,
            SQLRequest(request=query, params=params_id, allowedRolesRequester=_RI_ROLES),
            conn=conn,
        )
    db_request(
        current_user,
        SQLRequest(
            request=_UPDATE_Z_SCORE_QUERY,
            params={"z": doublant.z_score, "id": doublant.id_etudiant},
            allowedRolesRequester=_RI_ROLES,
        ),
        conn=conn,
    )


def _compute_filiere_stats(
    students: list[dict[str, Any]],
) -> dict[Any, tuple[float, float]]:
    notes_by_filiere: dict[Any, list[float]] = {}
    for student in students:
        note = student.get("mobility_note")
        if note is not None:
            notes_by_filiere.setdefault(student.get("id_filiere"), []).append(float(note))
    return {
        filiere_id: (statistics.fmean(notes), statistics.pstdev(notes))
        for filiere_id, notes in notes_by_filiere.items()
        if notes
    }


def _compute_z_score(
    note: float | int | str | None, filiere_stats: tuple[float, float] | None
) -> float:
    if note is None or filiere_stats is None:
        return 0.0
    mean, std = filiere_stats
    if std <= 0:
        return 0.0
    return round((float(note) - mean) / std, _Z_SCORE_PRECISION)


def _recompute_regular_z_scores(
    current_user: User, conn: Connection, doublant_ids: set[int]
) -> None:
    all_students = db_request(
        current_user,
        SQLRequest(request=_FOURTH_YEAR_STUDENTS_QUERY, allowedRolesRequester=_RI_ROLES),
        conn=conn,
    )
    regular_students = [
        student for student in (all_students or []) if student["id_etudiant"] not in doublant_ids
    ]
    stats_map = _compute_filiere_stats(regular_students)
    for student in regular_students:
        z_score = _compute_z_score(
            student.get("mobility_note"), stats_map.get(student.get("id_filiere"))
        )
        db_request(
            current_user,
            SQLRequest(
                request=_UPDATE_Z_SCORE_QUERY,
                params={"z": z_score, "id": student["id_etudiant"]},
                allowedRolesRequester=_RI_ROLES,
            ),
            conn=conn,
        )


@router.get(
    "/university/admin/mobility/diagnostics",
    tags=["admin", "mobility"],
    summary="Get statistics and diagnostics for mobility procedure",
    response_model=None,
)
def get_mobility_diagnostics(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    result = db_request(
        current_user, SQLRequest(request=_DIAGNOSTICS_QUERY, allowedRolesRequester=_RI_ROLES)
    )
    return _summarize_diagnostics(result or [])


@router.post(
    "/university/admin/mobility/assignment/close",
    tags=["admin", "mobility"],
    summary="Decline all pending assignments to close the acceptance phase",
    response_model=None,
)
def close_assignment_phase(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    with get_connection() as conn:
        db_request(
            current_user,
            SQLRequest(
                request="UPDATE MOB_assignment SET status = 'declined' WHERE status = 'pending'",
                allowedRolesRequester=_RI_ROLES,
            ),
            conn=conn,
        )
        sync_db_remaining_places(current_user, conn=conn)
    return {"message": "Toutes les affectations en attente ont été refusées."}


@router.post(
    "/university/admin/campaign/launch",
    tags=["admin", "mobility"],
    summary="Lancer la campagne et calculer les Z-scores",
    response_model=None,
)
def launch_mobility_campaign(
    payload: CampaignLaunchRequestPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> object:
    with get_connection() as conn:
        # Le lancement ouvre la saisie des vœux ; d'abord, pour verrouiller la campagne.
        reopen_wishes(current_user, conn)
        doublant_ids: set[int] = set()
        for doublant in payload.doublants or []:
            doublant_ids.add(doublant.id_etudiant)
            _apply_doublant_override(current_user, conn, doublant)
        _recompute_regular_z_scores(current_user, conn, doublant_ids)
    return {"message": "Campagne lancée et scores calculés avec succès."}


@router.get(
    "/university/admin/campaign/doublant/{id_etudiant:int}",
    tags=["admin", "mobility"],
    summary="Vérifier un étudiant doublant avant l'ajout",
    response_model=None,
)
def verify_doublant(
    id_etudiant: int, current_user: Annotated[User, Depends(get_current_active_user)]
) -> object:
    result = db_request(
        current_user,
        SQLRequest(
            request=_VERIFY_DOUBLANT_QUERY,
            params={"id": id_etudiant},
            allowedRolesRequester=_RI_ROLES,
        ),
    )
    if not result:
        raise HTTPException(status_code=404, detail="Étudiant introuvable.")
    student = result[0]
    if student["annee"] != _FOURTH_YEAR:
        raise HTTPException(
            status_code=400,
            detail=f"L'étudiant est en année {student['annee']} (doit être en 4ème année).",
        )
    return student
