"""Export Excel de l'état des places par université partenaire."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from api.dependencies import get_current_active_user
from models.request import SQLRequest
from models.user import User

from ._db import db_request
from ._excel import build_excel_response
from .assignments import sync_db_remaining_places

router = APIRouter()

_RI_ROLES = ["relations_internationales"]
_SEMESTER_8 = 8
_SEMESTER_9 = 9
_YEAR_4 = 4
_YEAR_5 = 5

_PLACES_QUERY = """
    SELECT
        u.id_partner_university,
        u.name AS "university_name",
        u.country,
        COALESCE(u."S8_total_places", 0) AS "S8_total",
        COALESCE(u."S9_total_places", 0) AS "S9_total",
        COALESCE(u."S8_total_places", 0) AS "S8_restant",
        COALESCE(u."S9_total_places", 0) AS "S9_restant",
        f.nom_filiere,
        pl.annee,
        pl.number_of_places AS "filiere_total",
        pl.number_of_places AS "filiere_restant"
    FROM MOB_partner_university u
    LEFT JOIN MOB_partner_university_places pl
        ON u.id_partner_university = pl.id_partner_university
    LEFT JOIN LNM_filiere f ON pl.id_filiere = f.id_filiere
    WHERE u.type != 'stage'
    ORDER BY u.name ASC, f.nom_filiere ASC, pl.annee ASC
"""

_FILIERES_QUERY = "SELECT nom_filiere FROM LNM_filiere ORDER BY nom_filiere ASC"

_ACCEPTED_ASSIGNMENTS_QUERY = """
    SELECT a.id_partner_university, a.id_semestre, f.nom_filiere
    FROM MOB_assignment a
    JOIN LNM_etudiant e ON a.id_etudiant = e.id_etudiant
    JOIN LNM_promo p ON e.id_promo = p.id_promo
    JOIN LNM_filiere f ON p.id_filiere = f.id_filiere
    WHERE a.status = 'accepted'
"""


def _count_taken_places(
    assignments: list[dict[str, Any]],
) -> tuple[dict[tuple[Any, Any], int], dict[tuple[Any, Any, Any], int]]:
    taken_global: dict[tuple[Any, Any], int] = {}
    taken_filiere: dict[tuple[Any, Any, Any], int] = {}
    for assignment in assignments:
        u_id = assignment.get("id_partner_university")
        sem = assignment.get("id_semestre")
        f_nom = assignment.get("nom_filiere")
        taken_global[(u_id, sem)] = taken_global.get((u_id, sem), 0) + 1
        taken_filiere[(u_id, sem, f_nom)] = taken_filiere.get((u_id, sem, f_nom), 0) + 1
    return taken_global, taken_filiere


def _build_places_headers(filieres: list[str]) -> list[str]:
    headers = [
        "Université",
        "Pays",
        "Total S8 Initial",
        "Total S8 Restant",
        "Total S9 Initial",
        "Total S9 Restant",
    ]
    for filiere in filieres:
        headers.extend([f"S8 {filiere} Initial", f"S8 {filiere} Restant"])
    for filiere in filieres:
        headers.extend([f"S9 {filiere} Initial", f"S9 {filiere} Restant"])
    return headers


def _semester_from_year(annee: int) -> int:
    if annee == _YEAR_4:
        return _SEMESTER_8
    if annee == _YEAR_5:
        return _SEMESTER_9
    return annee * 2


def _build_university_places_map(
    rows: list[dict[str, Any]],
    taken_global: dict[tuple[Any, Any], int],
    taken_filiere: dict[tuple[Any, Any, Any], int],
) -> dict[str, dict[str, Any]]:
    uni_map: dict[str, dict[str, Any]] = {}
    for row in rows:
        u_name = row.get("university_name", "")
        u_id = row.get("id_partner_university")
        if u_name not in uni_map:
            s8_tot = row.get("S8_total", 0)
            s9_tot = row.get("S9_total", 0)
            uni_map[u_name] = {
                "pays": row.get("country", ""),
                "S8_total": s8_tot,
                "S9_total": s9_tot,
                "S8_restant": max(0, s8_tot - taken_global.get((u_id, _SEMESTER_8), 0)),
                "S9_restant": max(0, s9_tot - taken_global.get((u_id, _SEMESTER_9), 0)),
                "filieres": {},
            }
        annee = row.get("annee")
        nom_filiere = row.get("nom_filiere")
        if annee and nom_filiere:
            sem_num = _semester_from_year(annee)
            fil_tot = row.get("filiere_total", 0)
            taken = taken_filiere.get((u_id, sem_num, nom_filiere), 0)
            uni_map[u_name]["filieres"][f"S{sem_num}_{nom_filiere}"] = {
                "total": fil_tot,
                "restant": max(0, fil_tot - taken),
            }
    return uni_map


def _format_university_row(u_name: str, entry: dict[str, Any], filieres: list[str]) -> list[Any]:
    row_data: list[Any] = [
        u_name,
        entry["pays"],
        entry["S8_total"],
        entry["S8_restant"],
        entry["S9_total"],
        entry["S9_restant"],
    ]
    for sem_prefix in ("S8", "S9"):
        for filiere in filieres:
            slot = entry["filieres"].get(f"{sem_prefix}_{filiere}")
            row_data.extend([slot["total"], slot["restant"]] if slot else ["", ""])
    return row_data


@router.get(
    "/university/admin/places/export",
    tags=["admin", "mobility"],
    summary="Export partner university places status to Excel",
    response_model=None,
)
def export_admin_places(current_user: Annotated[User, Depends(get_current_active_user)]) -> object:
    sync_db_remaining_places(current_user)
    places_rows = db_request(
        current_user, SQLRequest(request=_PLACES_QUERY, allowedRolesRequester=_RI_ROLES)
    )
    filieres_rows = db_request(
        current_user, SQLRequest(request=_FILIERES_QUERY, allowedRolesRequester=_RI_ROLES)
    )
    assign_rows = db_request(
        current_user,
        SQLRequest(request=_ACCEPTED_ASSIGNMENTS_QUERY, allowedRolesRequester=_RI_ROLES),
    )
    filieres = [row["nom_filiere"] for row in filieres_rows] if filieres_rows else []
    taken_global, taken_filiere = _count_taken_places(assign_rows or [])
    uni_map = _build_university_places_map(places_rows or [], taken_global, taken_filiere)
    rows = [_format_university_row(name, entry, filieres) for name, entry in uni_map.items()]
    return build_excel_response(
        "Etat des Places", _build_places_headers(filieres), rows, "Etat_Places"
    )
