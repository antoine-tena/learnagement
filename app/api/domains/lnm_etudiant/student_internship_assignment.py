"""Les écritures sur les stages : affecter un stage à un étudiant, changer son tuteur, le retirer.

Qui peut quoi : le rôle « responsable_etudes », ou un enseignant dont une responsabilité « stage »
couvre la filière et l'année de la promo réelle de l'étudiant (jamais celles du corps de la
requête). Une dimension absente de la responsabilité est un joker.
"""

from enum import Enum
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from access_control.predicates import (
    internship_responsibility_covers,
    is_current_user_internship_responsible_for_stage,
    is_current_user_internship_responsible_for_student,
)
from api.dependencies import Rows, db_request, get_current_active_user
from models.request import SQLRequest
from models.user import User

router = APIRouter()

STUDY_MANAGER_ROLE = "responsable_etudes"
INTERNSHIP_TAGS: list[str | Enum] = ["administratif", "student", "internship"]
# Au moins une responsabilité « stage », quel que soit son périmètre.
ANY_INTERNSHIP_RESPONSIBILITY = {"type_objet": "stage", "filiere": "any", "annee": "any"}

INSERT_INTERNSHIP = """
    INSERT INTO LNM_stage (entreprise, intitule, description, ville,
        date_debut, date_fin, nature, id_etudiant)
    VALUES (:entreprise, :intitule, :description, :ville,
        :date_debut, :date_fin, :nature, :id_etudiant)
"""

INSERT_INTERNSHIP_WITH_TEACHER = """
    INSERT INTO LNM_stage (entreprise, intitule, description, ville,
        date_debut, date_fin, nature, id_etudiant, id_enseignant)
    VALUES (:entreprise, :intitule, :description, :ville,
        :date_debut, :date_fin, :nature, :id_etudiant, :id_enseignant)
"""


@router.get(
    "/etudiants/stage_assignable",
    tags=INTERNSHIP_TAGS,
    summary="Étudiants auxquels l'utilisateur peut affecter un stage",
    description="Responsable des études : tous les étudiants. "
    "Enseignant : les étudiants couverts par une de ses responsabilités « stage » "
    "(filière et année de la promo). Même règle que POST /etudiants/{id}/stage.",
    response_model=None,
)
def get_etudiants_stage_assignable(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    rows = db_request(
        current_user,
        SQLRequest(
            request="""
            SELECT e.id_etudiant, e.nom, e.prenom,
                   f.nom_filiere AS "filiere", p.annee AS "annee"
            FROM LNM_etudiant e
            JOIN LNM_promo p   ON p.id_promo   = e.id_promo
            JOIN LNM_filiere f ON f.id_filiere = p.id_filiere
            ORDER BY e.nom, e.prenom
        """,
            allowedRolesRequester={
                "roles": [STUDY_MANAGER_ROLE],
                "any": [ANY_INTERNSHIP_RESPONSIBILITY],
            },
        ),
    )
    if STUDY_MANAGER_ROLE in current_user.roles:
        return rows
    if current_user.main_role != "enseignant":
        return []
    return [
        row
        for row in rows
        if internship_responsibility_covers(current_user, row["filiere"], row["annee"])
    ]


@router.post(
    "/etudiants/{id_etudiant:int}/stage",
    tags=INTERNSHIP_TAGS,
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def post_etudiant_stage(
    id_etudiant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    data: dict[str, Any],
) -> Rows:
    # ToDo convert parameters to be SQLAlchemy Core compatible when it will be up
    params = {
        "entreprise": data["entreprise"],
        "intitule": data["intitule"],
        "description": data["description"],
        "ville": data["ville"],
        "date_debut": data["date_debut"],
        "date_fin": data["date_fin"],
        "nature": data["nature"],
        "id_etudiant": id_etudiant,
    }
    if data.get("id_enseignant"):
        params["id_enseignant"] = data["id_enseignant"]
        sql = INSERT_INTERNSHIP_WITH_TEACHER
    else:
        sql = INSERT_INTERNSHIP
    request = SQLRequest(
        request=sql,
        params=params,
        allowedRolesRequester={
            "roles": [STUDY_MANAGER_ROLE],
            "predicate": is_current_user_internship_responsible_for_student,
        },
    )
    return db_request(current_user, request)


@router.patch(
    "/etudiants/{id_etudiant:int}/stages/{id_stage:int}",
    tags=INTERNSHIP_TAGS,
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def patch_etudiant_stage(
    id_etudiant: int,
    id_stage: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    data: dict[str, Any],
) -> Rows:
    # ToDo convert parameters to be SQLAlchemy Core compatible when it will be up
    request = SQLRequest(
        request="""
            UPDATE LNM_stage
            SET id_enseignant = %(id_enseignant)s
            WHERE id_stage = %(id_stage)s
        """,
        params={"id_enseignant": data["id_enseignant"], "id_stage": id_stage},
        allowedRolesRequester={
            "roles": [STUDY_MANAGER_ROLE],
            "predicate": is_current_user_internship_responsible_for_stage,
        },
    )
    return db_request(current_user, request)


@router.delete(
    "/etudiants/{id_etudiant:int}/stages/{id_stage:int}",
    tags=INTERNSHIP_TAGS,
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def delete_etudiant_stage(
    id_etudiant: int,
    id_stage: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = SQLRequest(
        request="""DELETE FROM LNM_stage WHERE id_stage= %(id_stage)s""",
        params={"id_stage": id_stage},
        allowedRolesRequester={
            "roles": [STUDY_MANAGER_ROLE],
            "predicate": is_current_user_internship_responsible_for_stage,
        },
    )
    return db_request(current_user, request)
