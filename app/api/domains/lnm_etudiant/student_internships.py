from typing import Annotated

from fastapi import APIRouter, Depends

from api.dependencies import Rows, db_request, get_current_active_user
from models.request import SQLRequest
from models.user import User

router = APIRouter()


@router.get(
    "/etudiants/stages",
    tags=[
        "administratif",
        "student",
        "internship",
    ],
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def get_etudiants_stages(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
            SELECT
                LNM_stage.id_stage,
                LNM_stage.`entreprise`,
                LNM_stage.`intitulé`,
                LNM_stage.`description`,
                LNM_stage.`ville`,
                DATE_FORMAT(LNM_stage.`date_debut`, '%Y-%m-%d') AS date_debut,
                DATE_FORMAT(LNM_stage.`date_fin`, '%Y-%m-%d') AS date_fin,
                LNM_stage.`nature`,
                ExplicitSecondaryKs_LNM_etudiant.ExplicitSecondaryK AS student_fullname,
                LNM_etudiant.mail,
                LNM_etudiant.id_etudiant,
                ExplicitSecondaryKs_LNM_promo.ExplicitSecondaryK AS filiere,
                ExplicitSecondaryKs_LNM_enseignant.ExplicitSecondaryK AS teacher_fullname,
                LNM_enseignant.id_enseignant,
                LNM_enseignant.mail AS teacher_mail,
                CASE
                    WHEN LNM_stage.id_stage IS NULL THEN 'no-internship'
                    WHEN LNM_enseignant.id_enseignant IS NULL THEN 'pending'
                    ELSE 'completed'
                END AS status
            FROM LNM_etudiant
            JOIN ExplicitSecondaryKs_LNM_etudiant
                ON ExplicitSecondaryKs_LNM_etudiant.id_etudiant = LNM_etudiant.id_etudiant
            JOIN LNM_promo ON LNM_promo.id_promo = LNM_etudiant.id_promo
            JOIN LNM_filiere ON LNM_filiere.id_filiere = LNM_promo.id_filiere
            JOIN ExplicitSecondaryKs_LNM_promo
                ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_promo.id_promo
            LEFT JOIN LNM_stage ON LNM_stage.id_etudiant = LNM_etudiant.id_etudiant
            LEFT JOIN LNM_enseignant ON LNM_enseignant.id_enseignant = LNM_stage.id_enseignant
            LEFT JOIN ExplicitSecondaryKs_LNM_enseignant
                ON ExplicitSecondaryKs_LNM_enseignant.id_enseignant = LNM_enseignant.id_enseignant;
                    """,
        "allowedRolesRequester": ["responsable_etudes", "responsable_stages", "enseignant"],
    }
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/etudiants/without_stage",
    tags=["administratif", "student", "internship"],
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def get_etudiants_without_stage(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
            SELECT `LNM_etudiant`.`id_etudiant`,
                   `LNM_etudiant`.`nom`,
                   `LNM_etudiant`.`prenom`,
                   ExplicitSecondaryKs_LNM_promo.ExplicitSecondaryK AS "promo"
            FROM `LNM_etudiant`
                     JOIN ExplicitSecondaryKs_LNM_promo
                         ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_etudiant.id_promo
            WHERE `LNM_etudiant`.`id_etudiant`
                      NOT IN ( SELECT `LNM_stage`.`id_etudiant` FROM `LNM_stage` WHERE 1)
                    """,
        "allowedRolesRequester": ["responsable_etudes", "responsable_stages"],
    }
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/etudiants/{id_etudiant:int}/stages",
    tags=[
        "administratif",
        "student",
        "internship",
    ],
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def get_etudiant_stages(
    id_etudiant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
            SELECT LNM_stage.`id_stage`,
                   ExplicitSecondaryKs_LNM_etudiant.ExplicitSecondaryK AS "étudiant",
                   ExplicitSecondaryKs_LNM_promo.ExplicitSecondaryK AS "promo",
                   LNM_stage.`entreprise`,
                   LNM_stage.`intitulé`,
                   LNM_stage.`description`,
                   LNM_stage.`ville`,
                   DATE_FORMAT(LNM_stage.`date_debut`, '%Y-%m-%d') AS date_debut,
                   DATE_FORMAT(LNM_stage.`date_fin`, '%Y-%m-%d') AS date_fin,
                   LNM_stage.`nature`,
                   ExplicitSecondaryKs_LNM_enseignant.ExplicitSecondaryK AS "enseignant"
            FROM `LNM_stage`
                     JOIN LNM_etudiant ON LNM_etudiant.id_etudiant = LNM_stage.id_etudiant
                     LEFT JOIN LNM_enseignant
                         ON LNM_enseignant.id_enseignant = LNM_stage.id_enseignant
                     JOIN ExplicitSecondaryKs_LNM_promo
                         ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_etudiant.id_promo
                     JOIN ExplicitSecondaryKs_LNM_etudiant
                         ON ExplicitSecondaryKs_LNM_etudiant.id_etudiant = LNM_etudiant.id_etudiant
                     LEFT JOIN ExplicitSecondaryKs_LNM_enseignant
                         ON ExplicitSecondaryKs_LNM_enseignant.id_enseignant
                             = LNM_enseignant.id_enseignant
            WHERE LNM_stage.id_etudiant = %(id_etudiant)s;
                    """,
        "params": {
            "id_etudiant": id_etudiant,
        },
        "allowedRolesRequester": {
            "roles": ["responsable_etudes", "responsable_stages"],
            "owner": {"role": "etudiant", "id": "id_etudiant"},
        },
    }
    return db_request(current_user, SQLRequest(**request))
