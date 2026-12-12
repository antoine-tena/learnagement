import logging
import re
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from api.dependencies import db_request, get_current_active_user
from db.connection import get_connection
from models.request import SQLRequest
from models.user import User
from repositories.LNM_admin_requests import requests, __requests

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_STUDENTS_PER_IMPORT = 1000
_MAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


######################################################
#
# Format JSON standardisé (schema_version 1.0)
#
# {
#   "schema_version": "1.0",
#   "id_promo": 3,                      # optionnel : promo par défaut (ou "promo": "IDU FISE 4 Annecy")
#   "etudiants": [
#     {"nom": "Dupont", "prenom": "Alice", "mail": "alice@univ.fr"},
#     {"nom": "Martin", "prenom": "Bob",   "mail": "bob@univ.fr",   ,
#      "promo": "SEA FISE 3 Annecy"}     # surcharge la promo par défaut (id_promo ou promo)
#   ]
# }
#
# dry_run / skip_existing sont dans le corps (et non en query string) car les helpers
# du front (app_tools.post_endpoint) n'envoient qu'un corps JSON.
#
######################################################

class StudentIn(BaseModel):
    nom: str
    prenom: str
    mail: str
    id_promo: int | None = None
    promo: str | None = None  # nom explicite de la promo (ExplicitSecondaryK)

    @field_validator("nom", "prenom", "mail", "promo", mode="before")
    @classmethod
    def _strip(cls, v):
        if isinstance(v, str):
            return v.strip() or None  # "" -> None (refusé pour les champs obligatoires)
        return v

    @field_validator("mail")
    @classmethod
    def _check_mail(cls, v: str) -> str:
        v = v.lower()
        if not _MAIL_RE.match(v):
            raise ValueError("adresse mail invalide")
        return v


class StudentsImportPayload(BaseModel):
    schema_version: str = "1.0"
    id_promo: int | None = None
    promo: str | None = None
    dry_run: bool = False         # valide sans écrire
    skip_existing: bool = False   # ignore les étudiants déjà en base (sinon : erreur)
    etudiants: list[StudentIn] = Field(min_length=1, max_length=MAX_STUDENTS_PER_IMPORT)


######################################################
#
# Logique pure (sans accès BD) : facilement testable
#
######################################################

def analyse_import(payload: StudentsImportPayload,
                   promos: list[dict],
                   existing: list[dict]) -> dict:
    """
    Valide la liste et sépare : à créer / ignorés (déjà existants) / en erreur.
    Priorité de la promo : étudiant (id_promo > promo) puis défaut du fichier (id_promo > promo).
    """
    by_id = {int(p["id_promo"]): p["promo"] for p in promos}
    by_name = {str(p["promo"]).strip().lower(): int(p["id_promo"]) for p in promos}
    existing_mails = {str(e["mail"]).lower() for e in existing if e.get("mail")}


    def resolve_promo(s: StudentIn) -> tuple[int | None, str | None]:
        for ident, name in ((s.id_promo, s.promo), (payload.id_promo, payload.promo)):
            if ident is not None:
                return (ident, None) if ident in by_id else (None, f"Promotion inconnue (id_promo={ident})")
            if name:
                pid = by_name.get(name.lower())
                return (pid, None) if pid is not None else (None, f"Promotion inconnue ('{name}')")
        return None, "Aucune promotion indiquée (ni sur l'étudiant, ni par défaut)"

    to_create, skipped, errors = [], [], []
    seen_mails: set[str] = set()


    for i, s in enumerate(payload.etudiants):
        ident = {"index": i, "mail": s.mail}
        problems = []

        if s.mail in seen_mails:
            problems.append("Mail en double dans le fichier")

        seen_mails.add(s.mail)

        already = s.mail in existing_mails
        if already and payload.skip_existing and not problems:
            skipped.append({**ident, "message": "Déjà existant : ignoré"})
            continue
        if already and not payload.skip_existing:
            problems.append("Étudiant déjà existant (mail)")

        id_promo, err = resolve_promo(s)
        if err:
            problems.append(err)

        if problems:
            errors.append({**ident, "message": " ; ".join(problems)})
            continue

        to_create.append({"nom": s.nom, "prenom": s.prenom, "mail": s.mail, "id_promo": id_promo})

    return {"to_create": to_create, "skipped": skipped, "errors": errors}


######################################################
#
# Orchestration : lecture + validation + écriture dans UNE transaction
#
######################################################

def run_import(payload: StudentsImportPayload, current_user: User) -> dict:
    """
    Tout ou rien : la transaction (db.connection.get_connection) est validée à la sortie du
    'with', annulée si une requête échoue (ex. doublon détecté par la BD).
    Le rôle est contrôlé par db_request dès la première lecture, avant toute écriture.
    """
    with get_connection() as conn:
        promos = db_request(current_user, SQLRequest(**requests("get_promos")), conn=conn)
        existing = db_request(current_user, SQLRequest(**requests("get_etudiants_identifiers")), conn=conn)

        result = analyse_import(payload, promos, existing)
        report = {
            "dry_run": payload.dry_run,
            "committed": False,
            "total": len(payload.etudiants),
            "creatable": len(result["to_create"]),
            "created": 0,
            "skipped": result["skipped"],
            "errors": result["errors"],
        }

        # Simulation, erreurs de validation ou rien à créer : aucune écriture
        if payload.dry_run or result["errors"] or not result["to_create"]:
            return report

        for row in result["to_create"]:
            insert = requests("insert_etudiant")
            insert["params"] = row
            db_request(current_user, SQLRequest(**insert), conn=conn)

    report["created"] = len(result["to_create"])
    report["committed"] = True
    logger.info(f"User {current_user.id} created {report['created']} student(s)")
    return report


def _envelope(report: dict) -> dict:
    """Enveloppe attendue par front_DashPlotly/app_tools.python_endpoint ({"success", "data"})."""
    return {
        "success": True,
        "meta": {"version": "1", "type": "import_report"},
        "data": report,
        "errors": None,
    }


######################################################
#
# Post
#
######################################################

@router.post("/admin/etudiants/",
             tags=["administratif", "student"],
             summary="Create one student",
             description="Create one student and assign it to a promo (id_promo or promo name). "
                         "A rejected student is described in data.errors (data.committed = false).")
def create_etudiant(
    student: StudentIn,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    payload = StudentsImportPayload(etudiants=[student])
    return _envelope(run_import(payload, current_user))


@router.post("/admin/etudiants/import",
             tags=["administratif", "student"],
             summary="Import students from standardized JSON",
             description="Create several students and assign them to a promo. All or nothing: "
                         "any error in data.errors means nothing was written (data.committed = false). "
                         "dry_run=true validates only.")
def import_etudiants(
    payload: StudentsImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return _envelope(run_import(payload, current_user))