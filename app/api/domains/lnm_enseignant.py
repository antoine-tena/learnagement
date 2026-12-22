from typing import Annotated

import structlog
from fastapi import APIRouter, Depends

from api.dependencies import Rows, db_request, get_current_active_user
from db.dialect import distinct_list
from models.request import SQLRequest
from models.user import User

logger = structlog.get_logger(__name__)

router = APIRouter()

######################################################
#
# Get relative to all teachers : /enseignants/[fields]
#
######################################################


@router.get(
    "/enseignants",
    tags=["enseignant"],
    summary="Teachers",
    description="Return the list of teachers",
    response_model=None,
)
def enseignants(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
                        SELECT LNM_enseignant.id_enseignant,
                               LNM_enseignant.prenom,
                               LNM_enseignant.nom,
                               LNM_enseignant.mail,
                               LNM_enseignant.statut,
                               ExplicitSecondaryKs_LNM_enseignant."ExplicitSecondaryK"
                        FROM LNM_enseignant
                        JOIN ExplicitSecondaryKs_LNM_enseignant
                            ON ExplicitSecondaryKs_LNM_enseignant.id_enseignant
                                = LNM_enseignant.id_enseignant
                        ORDER BY "ExplicitSecondaryK";
                    """,
        "allowedRolesRequester": ["connected_user"],
    }
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/enseignant_responsabilite",
    tags=["enseignant"],
    summary="Teachers responsibilities",
    description="Return the list of teachers' responsibilities",
    response_model=None,
)
def enseignants_responsabilities(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": f"""
                        SELECT
        CONCAT(LNM_enseignant.prenom,' ',LNM_enseignant.nom) AS "responsable",
                            COUNT(MAQUETTE_module.id_module) AS "responsabilite",
        {distinct_list("MAQUETTE_module.code_module")} AS "modules"
                        FROM LNM_enseignant
                        JOIN MAQUETTE_module
                            ON MAQUETTE_module.id_responsable = LNM_enseignant.id_enseignant
                        GROUP BY LNM_enseignant.nom, LNM_enseignant.prenom;
                    """,
        "allowedRolesRequester": ["connected_user"],
    }
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/enseignants/charge",
    tags=["administratif", "enseignant"],
    summary="Teachers load",
    description="Return the list of teachers load",
    response_model=None,
)
def enseignants_load(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
                        SELECT LNM_enseignant.prenom, LNM_enseignant.nom,
                            sum(MAQUETTE_module_sequencage.duree_h)
                                AS "sum(MAQUETTE_module_sequencage.duree_h)"
                        FROM CLASS_session
                        JOIN LNM_enseignant
                            ON LNM_enseignant.id_enseignant = CLASS_session.id_enseignant
                        JOIN MAQUETTE_module_sequence
                            ON MAQUETTE_module_sequence.id_module_sequence
                                = CLASS_session.id_module_sequence
                        JOIN MAQUETTE_module_sequencage
                            ON MAQUETTE_module_sequencage.id_module_sequencage
                                = MAQUETTE_module_sequence.id_module_sequencage
                        GROUP BY LNM_enseignant.prenom, LNM_enseignant.nom;
                    """,
        "allowedRolesRequester": ["administratif"],
    }
    return db_request(current_user, SQLRequest(**request))


######################################################
#
# Get specific to 1 teacher : /enseignants/{id_enseignant:int}/[fields]
#
######################################################


@router.get(
    "/enseignants/{id_enseignant:int}/charge",
    tags=["administratif", "enseignant"],
    summary="Teachers load",
    description="Return the list of teachers load",
    response_model=None,
)
def enseignant_load(
    id_enseignant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        # ToDo convert parameters to be SQLAlchemy Core compatible when it is up
        "request": """SELECT
                            DATE_FORMAT(CLASS_session.schedule, '%Y-%m-%dT%H:%i') AS "schedule",
                            CAST(MAQUETTE_module_sequencage.duree_h AS FLOAT) AS "duree_h",
                            MAQUETTE_module.code_module,
                            MAQUETTE_module.nom,
                            MAQUETTE_module.id_semestre,
                            LNM_seance_type.type
            FROM CLASS_session
                JOIN LNM_enseignant ON LNM_enseignant.id_enseignant=CLASS_session.id_enseignant
                JOIN MAQUETTE_module_sequence
                    ON CLASS_session.id_module_sequence=MAQUETTE_module_sequence.id_module_sequence
                JOIN MAQUETTE_module_sequencage
                    ON MAQUETTE_module_sequence.id_module_sequencage
                        = MAQUETTE_module_sequencage.id_module_sequencage
                JOIN MAQUETTE_module
                    ON MAQUETTE_module_sequencage.id_module=MAQUETTE_module.id_module
                JOIN LNM_seance_type
                    ON LNM_seance_type.id_seance_type = MAQUETTE_module_sequencage.id_seance_type
            WHERE LNM_enseignant.id_enseignant = %(id_enseignant)s""",
        "params": {
            "id_enseignant": id_enseignant,
        },
        "allowedRolesRequester": {
            "roles": ["administratif"],
            "owner": {"role": "enseignant", "id": "id_enseignant"},
        },
    }
    # if(current_user.id == id_enseignant):
    #    request["allowedRolesRequester"] += [current_user.ExplicitSecondaryK]
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/enseignants/{id_enseignant:int}/stages",
    tags=[
        "administratif",
        "enseignant",
        "internship",
    ],
    summary="Students",
    description="Return the list of students",
    response_model=None,
)
def get_etudiants_stages(
    id_enseignant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
            SELECT LNM_stage.id_stage,
                   ExplicitSecondaryKs_LNM_etudiant."ExplicitSecondaryK" AS "étudiant",
                   ExplicitSecondaryKs_LNM_promo."ExplicitSecondaryK" AS "promo",
                   LNM_stage.entreprise,
                   LNM_stage.intitule,
                   LNM_stage.description,
                   LNM_stage.ville,
                   DATE_FORMAT(LNM_stage.date_debut, '%Y-%m-%dT%H:%i') AS "date_debut",
                   DATE_FORMAT(LNM_stage.date_fin, '%Y-%m-%dT%H:%i') AS "date_fin",
                   LNM_stage.nature,
                   ExplicitSecondaryKs_LNM_enseignant."ExplicitSecondaryK" AS "enseignant"
            FROM LNM_stage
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
            WHERE LNM_stage.id_enseignant = %(id_enseignant)s;
                    """,
        "params": {
            "id_enseignant": id_enseignant,
        },
        "allowedRolesRequester": {
            "roles": ["responsable_etudes", "responsable_stages"],
            "owner": {"role": "enseignant", "id": "id_enseignant"},
        },
    }
    # if(current_user.id == id_enseignant):
    #    request["allowedRolesRequester"] += [current_user.ExplicitSecondaryK]
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/enseignant/{id_enseignant:int}/module_responsabilities",
    tags=["administratif", "enseignant"],
    summary="Modules dont l'enseignant est responsable",
    description="Return the modules the teacher is responsible for",
    response_model=None,
)
def get_enseignant_module_responsabilities(
    id_enseignant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
            SELECT DISTINCT
                MAQUETTE_module.id_module, MAQUETTE_module.code_module, MAQUETTE_module.nom
            FROM MAQUETTE_module
            JOIN LNM_enseignant
                ON LNM_enseignant.id_enseignant = MAQUETTE_module.id_responsable
            WHERE LNM_enseignant.id_enseignant = %(id_enseignant)s;
                    """,
        "params": {"id_enseignant": id_enseignant},
        "allowedRolesRequester": {
            "roles": ["responsable_etudes"],
            "owner": {"role": "enseignant", "id": "id_enseignant"},
        },
    }
    return db_request(current_user, SQLRequest(**request))


@router.get(
    "/enseignant/{id_enseignant:int}/filieres",
    tags=["administratif", "enseignant"],
    summary="Filieres de l'enseignant",
    description="Return the list of filieres de l'enseignant",
    response_model=None,
)
def get_enseignant_filieres(
    id_enseignant: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = {
        "request": """
            SELECT DISTINCT
                LNM_filiere.id_filiere, LNM_filiere.nom_filiere, LNM_filiere.nom_long
            FROM LNM_filiere
            JOIN LNM_promo ON LNM_promo.id_filiere = LNM_filiere.id_filiere
            JOIN MAQUETTE_learning_unit ON MAQUETTE_learning_unit.id_promo = LNM_promo.id_promo
            JOIN MAQUETTE_module_as_learning_unit
                ON MAQUETTE_module_as_learning_unit.id_learning_unit
                    = MAQUETTE_learning_unit.id_learning_unit
            JOIN MAQUETTE_module
                ON MAQUETTE_module.id_module = MAQUETTE_module_as_learning_unit.id_module
            JOIN LNM_enseignant
                ON LNM_enseignant.id_enseignant = MAQUETTE_module.id_responsable
            WHERE LNM_enseignant.id_enseignant = %(id_enseignant)s;
                    """,
        "params": {"id_enseignant": id_enseignant},
        "allowedRolesRequester": {
            "roles": ["responsable_etudes"],
            "owner": {"role": "enseignant", "id": "id_enseignant"},
        },
    }
    return db_request(current_user, SQLRequest(**request))
