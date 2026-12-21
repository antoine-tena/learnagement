"""Export Excel des catégories de diagnostics mobilité."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from api.dependencies import get_current_active_user
from models.request import SQLRequest
from models.user import User

from ._db import db_request
from ._excel import build_excel_response

router = APIRouter()

_RI_ROLES = ["relations_internationales"]
_EMPTY_SUBMISSION_MARKERS = frozenset(
    {"", "none", "null", "0000-00-00 00:00:00", "0000-00-00", "0"}
)
_NO_WISH_COUNT_CATEGORIES = frozenset({"retardataires", "validated"})

_BASE_HEADERS = [
    "ID Etudiant",
    "Nom",
    "Prénom",
    "Email",
    "Filière",
    "Statut Etudiant",
    "Note de Mobilité",
]

_DIAGNOSTICS_QUERY = """
    SELECT
        e.id_etudiant,
        e.nom,
        e.prenom,
        e.mail,
        f.nom_filiere,
        s.nom_statut,
        e.mobility_note,
        e.mobility_completed,
        (SELECT COUNT(w.id_partner_university) FROM MOB_wish w
            WHERE w.id_etudiant = e.id_etudiant) AS "wish_count",
        (SELECT MAX(w.submission_date) FROM MOB_wish w
            WHERE w.id_etudiant = e.id_etudiant) AS "last_submission_date"
    FROM LNM_etudiant e
    JOIN LNM_promo p ON e.id_promo = p.id_promo
    JOIN LNM_filiere f ON p.id_filiere = f.id_filiere
    JOIN LNM_statut s ON p.id_statut = s.id_statut
    WHERE p.annee = 4
    ORDER BY e.nom ASC, e.prenom ASC
"""


def _is_wish_submitted(last_sub: object) -> bool:
    if last_sub is None:
        return False
    return str(last_sub).strip().lower() not in _EMPTY_SUBMISSION_MARKERS


def _matches_diagnostic_category(row: dict[str, Any], category: str) -> bool:
    wish_count = row.get("wish_count", 0)
    is_completed = row.get("mobility_completed") == 1
    is_submitted = _is_wish_submitted(row.get("last_submission_date"))
    return (
        (category == "validated" and is_completed)
        or (category == "remaining" and not is_completed)
        or (category == "submitted" and wish_count > 0 and is_submitted)
        or (category == "in_progress" and wish_count > 0 and not is_submitted)
        or (category == "retardataires" and wish_count == 0)
    )


def _format_diagnostic_row(student: dict[str, Any], include_wish_count: bool) -> list[Any]:
    row = [
        student.get("id_etudiant", ""),
        student.get("nom", ""),
        student.get("prenom", ""),
        student.get("mail", ""),
        student.get("nom_filiere", ""),
        student.get("nom_statut", ""),
        student.get("mobility_note", ""),
    ]
    if include_wish_count:
        row.append(student.get("wish_count", 0))
    return row


@router.get(
    "/university/admin/mobility/diagnostics/export/{category}",
    tags=["admin", "mobility"],
    summary="Export specific diagnostic category to Excel",
    response_model=None,
)
def export_mobility_diagnostics(
    category: str, current_user: Annotated[User, Depends(get_current_active_user)]
) -> object:
    students = db_request(
        current_user, SQLRequest(request=_DIAGNOSTICS_QUERY, allowedRolesRequester=_RI_ROLES)
    )
    filtered = [row for row in (students or []) if _matches_diagnostic_category(row, category)]
    include_wish_count = category not in _NO_WISH_COUNT_CATEGORIES
    headers = (
        [*_BASE_HEADERS, "Nombre de vœux enregistrés"]
        if include_wish_count
        else list(_BASE_HEADERS)
    )
    rows = [_format_diagnostic_row(student, include_wish_count) for student in filtered]
    return build_excel_response(f"Export {category.capitalize()}", headers, rows, category)
