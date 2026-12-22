import logging

from dotenv import load_dotenv
import os
import pandas as pd
import requests
import io
from requests import HTTPError

import app_tools

load_dotenv()

START_DATE_TAKEN_MESSAGE = "Cet étudiant a déjà un stage qui commence à cette date."


def get_stages_by_supervisorId(token, supervisorId):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(f"/enseignants/{supervisorId}/stages"), token=token
    )
    return df


def get_stages_by_studentId(token, studentId):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(f"/etudiants/{studentId}/stages"), token=token
    )
    return df


def get_stages_with_supervisorId(token):
    stages = _recorded_stages(token)
    return stages if stages.empty else stages[stages["id_enseignant"].notna()]


def get_stages_without_supervisorId(token):
    stages = _recorded_stages(token)
    return stages if stages.empty else stages[stages["id_enseignant"].isna()]


def _recorded_stages(token):
    """Les lignes qui portent un stage : la route rend aussi les étudiants qui n'en ont pas."""
    rows = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url("/etudiants/stages"), token=token
    )
    return rows if rows.empty else rows[rows["id_stage"].notna()]


def get_internship_locations(token):
    """Les nombres de stages par ville et par promo, dans les filières du lecteur."""
    return app_tools.get_endpoint(
        url=app_tools.get_python_backend_url("/etudiants/stages/locations"), token=token
    )


def get_students_without_stage(token):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url("/etudiants/without_stage"), token=token
    )
    return df


def add_stage(
    token, entreprise, sujet, mission, ville, start_date, end_date, id_etudiant, id_enseignant
):
    try:
        df = app_tools.post_endpoint(
            url=app_tools.get_python_backend_url(f"/etudiants/{id_etudiant}/stage"),
            data={
                "entreprise": entreprise,
                "intitule": sujet,
                "description": mission,
                "ville": ville,
                "date_debut": start_date,
                "date_fin": end_date,
                "nature": "",
                "id_etudiant": id_etudiant,
                "id_enseignant": id_enseignant,
            },
            token=token,
        )
        return "Data saved successfully"
    except Exception as e:
        if isinstance(e, HTTPError) and e.response is not None and e.response.status_code == 409:
            return START_DATE_TAKEN_MESSAGE
        logging.exception(e)
        return str(e)


def set_internship_supervisor(token, id_etudiant, id_stage, new_supervisor_id):
    df = app_tools.patch_endpoint(
        url=app_tools.get_python_backend_url(f"/etudiants/{id_etudiant}/stages/{id_stage}"),
        data={"id_enseignant": new_supervisor_id},
        token=token,
    )
    return df


def remove_stage(token, id_etudiant, id_stage):
    df = app_tools.delete_endpoint(
        url=app_tools.get_python_backend_url(f"/etudiants/{id_etudiant}/stages/{id_stage}"),
        token=token,
    )
    return df
