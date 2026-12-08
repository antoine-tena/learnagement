"""La logique pure d'un ajout d'étudiants, sans accès à la base : facile à tester."""

from dataclasses import dataclass
from typing import Any

from .schemas import StudentIn, StudentsImportPayload

type Row = dict[str, Any]

DUPLICATE_IN_FILE = "Mail en double dans le fichier"
ALREADY_EXISTS = "Étudiant déjà existant (mail)"
ALREADY_IGNORED = "Déjà existant : ignoré"
TAKEN_BY_OTHER_PERSON = "Mail déjà utilisé par un enseignant ou un administratif"
NO_PROMO = "Aucune promotion indiquée (ni sur l'étudiant, ni par défaut)"


def resolve_promo(
    student: StudentIn,
    payload: StudentsImportPayload,
    promo_ids: set[int],
    promo_by_name: dict[str, int],
) -> tuple[int | None, str | None]:
    """La promo de l'étudiant : (id_promo puis promo) de l'étudiant, puis ceux du fichier."""
    for identifier, name in ((student.id_promo, student.promo), (payload.id_promo, payload.promo)):
        if identifier is not None:
            if identifier in promo_ids:
                return identifier, None
            return None, f"Promotion inconnue (id_promo={identifier})"
        if name:
            found = promo_by_name.get(name.lower())
            return (found, None) if found is not None else (None, f"Promotion inconnue ('{name}')")
    return None, NO_PROMO


def mails_of(rows: list[Row]) -> set[str]:
    return {str(row["mail"]).lower() for row in rows if row.get("mail")}


@dataclass
class ImportLookup:
    """Ce que la base sait déjà : les promos, les mails des étudiants et des autres personnes."""

    promo_ids: set[int]
    promo_by_name: dict[str, int]
    existing_mails: set[str]
    other_mails: set[str]


def mail_problems(student: StudentIn, is_duplicate: bool, lookup: ImportLookup) -> list[str]:
    problems = []
    if is_duplicate:
        problems.append(DUPLICATE_IN_FILE)
    if student.mail in lookup.other_mails:
        problems.append(TAKEN_BY_OTHER_PERSON)
    return problems


def sort_student(
    student: StudentIn,
    index: int,
    is_duplicate: bool,
    payload: StudentsImportPayload,
    lookup: ImportLookup,
) -> tuple[str, Row]:
    """Range un étudiant : ("to_create" | "skipped" | "errors", sa ligne)."""
    identity = {"index": index, "mail": student.mail}
    problems = mail_problems(student, is_duplicate, lookup)
    is_existing = student.mail in lookup.existing_mails
    if is_existing and payload.skip_existing and not problems:
        return "skipped", {**identity, "message": ALREADY_IGNORED}
    if is_existing and not payload.skip_existing:
        problems.append(ALREADY_EXISTS)

    id_promo, promo_error = resolve_promo(student, payload, lookup.promo_ids, lookup.promo_by_name)
    if promo_error:
        problems.append(promo_error)
    if problems:
        return "errors", {**identity, "message": " ; ".join(problems)}
    created = {"nom": student.nom, "prenom": student.prenom, "mail": student.mail}
    return "to_create", {**created, "id_promo": id_promo}


def analyse_import(
    payload: StudentsImportPayload,
    promos: list[Row],
    existing: list[Row],
    other_people: list[Row] | None = None,
) -> dict[str, list[Row]]:
    """Valide la liste et sépare : à créer, ignorés (déjà existants) et en erreur.

    Priorité de la promo : l'étudiant (id_promo avant promo), puis le défaut du fichier.
    `existing` : les étudiants en base ; `other_people` : les enseignants et administratifs.
    """
    lookup = ImportLookup(
        promo_ids={int(promo["id_promo"]) for promo in promos},
        promo_by_name={str(p["promo"]).strip().lower(): int(p["id_promo"]) for p in promos},
        existing_mails=mails_of(existing),
        other_mails=mails_of(other_people or []),
    )
    sections: dict[str, list[Row]] = {"to_create": [], "skipped": [], "errors": []}
    seen_mails: set[str] = set()
    for index, student in enumerate(payload.etudiants):
        is_duplicate = student.mail in seen_mails
        seen_mails.add(student.mail)
        section, row = sort_student(student, index, is_duplicate, payload, lookup)
        sections[section].append(row)
    return sections
