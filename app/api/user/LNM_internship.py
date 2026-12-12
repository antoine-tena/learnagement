from api.dependencies import get_current_active_user, db_request
from fastapi import Depends
from models.request import SQLRequest
from models.user import User
from typing import Annotated, Dict, Any
from user.LNM_etudiant import router
from access_control.predicates import (
    is_current_user_internship_responsible_for_student,
    internship_responsibility_covers,
)

from repositories.LNM_internsip_requests import requests, __requests

######################################################
#
# Get
#
######################################################

@router.get("/etudiants/stages",
            tags=["administratif", "student",  "internship",],
            summary="Students",
            description="Return the list of students")
def get_etudiants_stages(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    request = {
        "request" : """
            SELECT 
                LNM_stage.id_stage,
                LNM_stage.entreprise, 
                LNM_stage.intitule, 
                LNM_stage.description, 
                LNM_stage.ville, 
                DATE_FORMAT(LNM_stage.date_debut, '%Y-%m-%d') AS "date_debut", 
                DATE_FORMAT(LNM_stage.date_fin, '%Y-%m-%d') AS "date_fin", 
                LNM_stage.nature,
                ExplicitSecondaryKs_LNM_etudiant.ExplicitSecondaryK AS "student_fullname",
                LNM_etudiant.mail,
                LNM_etudiant.id_etudiant,
                ExplicitSecondaryKs_LNM_promo.ExplicitSecondaryK AS "filiere",
                ExplicitSecondaryKs_LNM_enseignant.ExplicitSecondaryK AS "teacher_fullname",
                LNM_enseignant.id_enseignant,
                LNM_enseignant.mail AS teacher_mail,
                CASE
                    WHEN LNM_stage.id_stage IS NULL THEN 'no-internship'
                    WHEN LNM_enseignant.id_enseignant IS NULL THEN 'pending'
                    ELSE 'completed'
                END AS "status"
            FROM LNM_etudiant
            JOIN ExplicitSecondaryKs_LNM_etudiant ON ExplicitSecondaryKs_LNM_etudiant.id_etudiant = LNM_etudiant.id_etudiant
            JOIN LNM_promo ON LNM_promo.id_promo = LNM_etudiant.id_promo
            JOIN LNM_filiere ON LNM_filiere.id_filiere = LNM_promo.id_filiere
            JOIN ExplicitSecondaryKs_LNM_promo ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_promo.id_promo
            LEFT JOIN LNM_stage ON LNM_stage.id_etudiant = LNM_etudiant.id_etudiant
            LEFT JOIN LNM_enseignant ON LNM_enseignant.id_enseignant = LNM_stage.id_enseignant
            LEFT JOIN ExplicitSecondaryKs_LNM_enseignant ON ExplicitSecondaryKs_LNM_enseignant.id_enseignant = LNM_enseignant.id_enseignant;
                    """,
        "allowedRolesRequester": ["responsable_etudes", "responsable_stages", "enseignant"],
    }
    return db_request(current_user, SQLRequest(**request))

@router.get("/etudiants/stage_assignable",
            tags=["administratif", "student", "internship",],
            summary="Étudiants auxquels l'utilisateur peut affecter un stage",
            description="Responsable des études : tous les étudiants. "
                        "Enseignant : les étudiants couverts par une de ses responsabilités « stage » "
                        "(filière et année de la promo). Même règle que POST /etudiants/{id}/stage.")
def get_etudiants_stage_assignable(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    rows = db_request(current_user, SQLRequest(
        request="""
            SELECT e.id_etudiant, 
                   e.nom, 
                   e.prenom,
                   f.nom_filiere AS "filiere", 
                   p.annee AS "annee"
            FROM LNM_etudiant e
            JOIN LNM_promo p   ON p.id_promo   = e.id_promo
            JOIN LNM_filiere f ON f.id_filiere = p.id_filiere
            ORDER BY e.nom, e.prenom
        """,
        allowedRolesRequester={
            "roles": ["responsable_etudes"],
            # au moins une responsabilité « stage », quel que soit son périmètre
            "any": [{"type_objet": "stage", "filiere": "any", "annee": "any"}],
        },
    ))
    if "responsable_etudes" in current_user.roles:
        return rows
    if current_user.main_role != "enseignant":
        return []
    return [r for r in rows if internship_responsibility_covers(current_user, r["filiere"], r["annee"])]

######################################################
#
# Post
#
######################################################

@router.post("/etudiants/{id_etudiant:int}/stage",
            tags=["administratif", "student", "internship",],
            summary="Students",
            description="Return the list of students")
def post_etudiant_stage(
    id_etudiant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
    data: Dict[str, Any],
):
    # ToDo convert parameters to be SQLAlchemy Core compatible when it will be up
    if not 'id_enseignant' in data or not data['id_enseignant']:
        data['id_enseignant'] = 'null'
        request = {
            "request" : """ 
                        INSERT INTO LNM_stage (entreprise, intitule, description, ville, date_debut, date_fin, nature, id_etudiant) 
                        VALUES (%(entreprise)s, %(intitule)s, %(description)s, %(ville)s, %(date_debut)s, %(date_fin)s, %(nature)s, %(id_etudiant)s)
            """,
        }
    else:
        request = {
            "request" : """ 
                        INSERT INTO LNM_stage (entreprise, intitule, description, ville, date_debut, date_fin, nature, id_etudiant, id_enseignant) 
                        VALUES (%(entreprise)s, %(intitule)s, %(description)s, %(ville)s, %(date_debut)s, %(date_fin)s, %(nature)s, %(id_etudiant)s, %(id_enseignant)s)
            """,
        }
    request.update({
        "params": {
            "entreprise": data['entreprise'],
            "intitule": data['intitule'],
            "description": data['description'],
            "ville": data['ville'],
            "date_debut": data['date_debut'],
            "date_fin": data['date_fin'],
            "nature": data['nature'],
            "id_etudiant": id_etudiant,
            "id_enseignant": data['id_enseignant'],
        },
        "allowedRolesRequester": {
            "roles": ["responsable_etudes"],
            "predicate": is_current_user_internship_responsible_for_student,
        }
    })
    return db_request(current_user, SQLRequest(**request))

######################################################
#
# Delete
#
######################################################
@router.delete("/etudiants/{id_etudiant:int}/stages/{id_stage:int}",
              tags=["administratif", "student", "internship",],
              summary="Students",
              description="Return the list of students")
def delete_etudiant_stage(
        id_etudiant: int,
        id_stage: int,
        current_user: Annotated[User, Depends(get_current_active_user)],
):
    # Le périmètre de l'enseignant est celui de l'étudiant de l'URL : la requête ne touche
    # le stage que s'il appartient à cet étudiant.
    # ToDo convert parameters to be SQLAlchemy Core compatible when it will be up
    request = {
        "request": """
                   DELETE FROM LNM_stage
                   WHERE id_stage= %(id_stage)s 
                     AND id_etudiant = %(id_etudiant)s
                   """,
        "params": {
            "id_stage": id_stage,
            "id_etudiant": id_etudiant,
        },
        "allowedRolesRequester":  {
            "roles": ["responsable_etudes"],
            "predicate": is_current_user_internship_responsible_for_student,
        }
    }
    return db_request(current_user, SQLRequest(**request))

######################################################
#
# Patch
#
######################################################

@router.patch("/etudiants/{id_etudiant:int}/stages/{id_stage:int}",
             tags=["administratif", "student", "internship",],
             summary="Students",
             description="Return the list of students")
def patch_etudiant_stage(
        id_etudiant: int,
        id_stage: int,
        current_user: Annotated[User, Depends(get_current_active_user)],
        data: Dict[str, Any],
):
    # Le périmètre de l'enseignant est celui de l'étudiant de l'URL : la requête ne touche
    # le stage que s'il appartient à cet étudiant.
    # ToDo convert parameters to be SQLAlchemy Core compatible when it will be up
    request = {
        "request": """
                    UPDATE LNM_stage
                    SET id_enseignant = %(id_enseignant)s
                    WHERE id_stage = %(id_stage)s 
                      AND id_etudiant = %(id_etudiant)s
        """,
        "params": {
            "id_enseignant": data['id_enseignant'],
            "id_stage": id_stage,
            "id_etudiant": id_etudiant,
        },
        "allowedRolesRequester":  {
            "roles": ["responsable_etudes"],
            "predicate": is_current_user_internship_responsible_for_student,
        }
    }
    return db_request(current_user, SQLRequest(**request))
