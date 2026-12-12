"""L'ajout d'étudiants : lecture, validation et écriture dans une seule transaction."""

from typing import Any

import structlog
from fastapi import HTTPException, status
from sqlalchemy import Connection
from sqlalchemy.exc import DBAPIError

from api.dependencies import db_request, get_connection
from db.person_id import allocate_person_id, person_id_transaction
from models.request import SQLRequest
from models.user import User

from .analysis import Row, analyse_import
from .queries import (
    ADMIN_ROLES,
    GET_OTHER_PEOPLE_MAILS,
    GET_PROMOS,
    GET_STUDENTS_IDENTIFIERS,
    INSERT_STUDENT,
)
from .schemas import StudentsImportPayload

logger = structlog.get_logger(__name__)

# SQLSTATE que lève la procédure de la migration V0.4.3 (une personne dans une seule table).
PERSON_CONFLICT_SQLSTATE = "45000"
PERSON_CONFLICT_MESSAGE = "Un mail est déjà utilisé par un enseignant ou un administratif"


def is_person_conflict(error: DBAPIError) -> bool:
    """Vrai si le trigger de la base refuse un mail déjà pris dans une autre table de personnes."""
    return getattr(error.orig, "sqlstate", None) == PERSON_CONFLICT_SQLSTATE


def select_rows(user: User, conn: Connection, query: str) -> list[Row]:
    return db_request(user, SQLRequest(request=query, allowedRolesRequester=ADMIN_ROLES), conn=conn)


def insert_students(user: User, conn: Connection, students: list[Row]) -> None:
    """Écrit les étudiants ; un mail refusé par la base devient une erreur 409, pas une 500."""
    for student in students:
        params = {**student, "id_etudiant": allocate_person_id(conn)}
        request = SQLRequest(
            request=INSERT_STUDENT, params=params, allowedRolesRequester=ADMIN_ROLES
        )
        try:
            db_request(user, request, conn=conn)
        except DBAPIError as error:
            if is_person_conflict(error):
                raise HTTPException(status.HTTP_409_CONFLICT, PERSON_CONFLICT_MESSAGE) from error
            raise


def build_report(payload: StudentsImportPayload, sections: dict[str, list[Row]]) -> Row:
    return {
        "dry_run": payload.dry_run,
        "committed": False,
        "total": len(payload.etudiants),
        "creatable": len(sections["to_create"]),
        "created": 0,
        "skipped": sections["skipped"],
        "errors": sections["errors"],
    }


def run_import(payload: StudentsImportPayload, current_user: User) -> Row:
    """Tout ou rien : la transaction (`db.connection.get_connection`) est validée à la sortie du
    `with` et annulée si une requête échoue (ex. doublon détecté par la base).
    Le rôle est contrôlé par `db_request` dès la première lecture, avant toute écriture.
    """
    with person_id_transaction(get_connection) as conn:
        promos = select_rows(current_user, conn, GET_PROMOS)
        existing = select_rows(current_user, conn, GET_STUDENTS_IDENTIFIERS)
        other_people = select_rows(current_user, conn, GET_OTHER_PEOPLE_MAILS)

        sections = analyse_import(payload, promos, existing, other_people)
        report = build_report(payload, sections)

        # Simulation, erreurs de validation ou rien à créer : aucune écriture
        if payload.dry_run or sections["errors"] or not sections["to_create"]:
            return report

        insert_students(current_user, conn, sections["to_create"])

    report["created"] = len(sections["to_create"])
    report["committed"] = True
    logger.info("student_import.created", user_id=current_user.id, count=report["created"])
    return report


def envelope(report: Row) -> dict[str, Any]:
    """L'enveloppe qu'attendent les tableaux de bord (`python_endpoint`) : success et data."""
    return {
        "success": True,
        "meta": {"version": "1", "type": "import_report"},
        "data": report,
        "errors": None,
    }
