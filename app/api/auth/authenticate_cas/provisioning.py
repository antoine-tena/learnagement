"""Détermination de rôle/promo et provisionnement en base des utilisateurs CAS."""

import json
import os

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from api.dependencies import logger
from db.person_id import allocate_person_id, person_id_transaction
from models.user import UserInDB

from .schemas import CasUserProvision


def _determine_role_from_cas_groups(members: list[str]) -> str | None:
    """
    Détermine le rôle principal depuis les groupes CAS.
    Les groupes dans .env sont des CN (ex: "enseignants").
    """
    member_cns = set()
    for dn in members:
        parts = dn.split(",")
        if parts and parts[0].startswith("cn="):
            member_cns.add(parts[0][3:])

    def groups_from_env(key: str) -> set[str]:
        val = os.getenv(key, "").strip()
        return set(val.split()) if val else set()

    main_role = None

    if member_cns & groups_from_env("CAS_ALLOWED_GROUPS_4_ADMINISTRATIF"):
        main_role = "administratif"
    elif member_cns & groups_from_env("CAS_ALLOWED_GROUPS_4_ENSEIGNANT"):
        main_role = "enseignant"
    elif member_cns & groups_from_env("CAS_ALLOWED_GROUPS_4_ETUDIANT"):
        main_role = "etudiant"

    return main_role


def _determine_promo_from_cas_groups(members: list[str]) -> int | None:
    """
    Détermine l'id_promo d'un étudiant depuis ses groupes CAS
    en croisant avec CAS_ETUDIANTS_2_PROMO du .env.

    CAS_ETUDIANTS_2_PROMO est un JSON :
    [{"groupe": "idu4-fise", "promo": "IDU FISE 4 Annecy"}, ...]
    """
    import auth.authenticate_cas as pkg

    member_cns = set()
    for dn in members:
        parts = dn.split(",")
        if parts and parts[0].startswith("cn="):
            member_cns.add(parts[0][3:])

    raw = os.getenv("CAS_ETUDIANTS_2_PROMO", "[]")
    try:
        mapping = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error("auth.cas_promo_mapping_invalid", error=str(e))
        return None

    promo_name = next(
        (entry["promo"] for entry in mapping if entry["groupe"] in member_cns),
        None,
    )
    if promo_name is None:
        logger.warning("auth.cas_no_student_group", groups=member_cns)
        return None

    try:
        with pkg.get_connection() as conn:
            return conn.execute(
                text("""
                SELECT LNM_promo.id_promo
                FROM LNM_promo
                JOIN ExplicitSecondaryKs_LNM_promo
                  ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_promo.id_promo
                WHERE LOWER(ExplicitSecondaryKs_LNM_promo."ExplicitSecondaryK") = LOWER(:promo_name)
            """),
                {"promo_name": promo_name},
            ).scalar()
    except Exception as e:
        logger.error("auth.cas_promo_lookup_failed", promo=promo_name, error=str(e))
        return None


_CAS_INSERT_SQL: dict[str, str] = {
    "enseignant": """
        INSERT INTO LNM_enseignant
            (id_enseignant, prenom, nom, mail, login, intern_account, password)
        VALUES (:person_id, :prenom, :nom, :mail, :login, 0, NULL)
    """,
    "administratif": """
        INSERT INTO LNM_administratif
            (id_administratif, nom, prenom, mail, login, intern_account, password)
        VALUES (:person_id, :nom, :prenom, :mail, :login, 0, NULL)
    """,
    "etudiant": """
        INSERT INTO LNM_etudiant
            (id_etudiant, nom, prenom, mail, login, intern_account, password, id_promo)
        VALUES (:person_id, :nom, :prenom, :mail, :login, 0, NULL, :id_promo)
    """,
}


def _create_cas_user(data: CasUserProvision, main_role: str) -> UserInDB | None:
    import auth.authenticate_cas as pkg

    sql = _CAS_INSERT_SQL.get(main_role)
    if sql is None:
        logger.error("auth.cas_unknown_role", main_role=main_role)
        return None

    params: dict[str, object] = {
        "prenom": data.prenom,
        "nom": data.nom,
        "mail": data.email,
        "login": data.login,
    }
    if main_role == "etudiant":
        id_promo = _determine_promo_from_cas_groups(data.members)
        if id_promo is None:
            logger.error("auth.cas_promo_not_found", groups=data.members)
            return None
        params["id_promo"] = id_promo

    try:
        with person_id_transaction(pkg.get_connection) as conn:
            params["person_id"] = allocate_person_id(conn)
            conn.execute(text(sql), params)
    except IntegrityError:
        logger.warning("auth.cas_already_provisioned")
    except Exception as e:
        logger.error("auth.cas_provisioning_db_error", error=str(e))
        return None

    return pkg.get_user(data.login)
