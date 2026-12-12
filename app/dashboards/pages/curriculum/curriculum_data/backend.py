"""Lecture de la maquette en base par l'API."""

import logging

import pandas as pd
from requests import HTTPError, RequestException

import app_tools


def get_maquette(token, nom_filiere) -> tuple[pd.DataFrame | None, str | None]:
    """-> (maquette en base, message d'erreur)"""
    try:
        df = app_tools.get_endpoint(
            url=app_tools.get_python_backend_url(f"/filieres/{nom_filiere}/maquette"), token=token
        )
    except HTTPError as e:
        if e.response is not None and e.response.status_code == 403:
            return None, (
                f"Accès refusé à la maquette {nom_filiere} : réservé au responsable des études "
                f"et aux responsables de la filière {nom_filiere}."
            )
        return None, f"Erreur du backend pour {nom_filiere} : {e}"
    except RequestException as e:
        logging.warning("Backend injoignable (%s)", type(e).__name__)
        return None, "Backend injoignable."
    return df, None


def load_maquettes(token, filieres) -> tuple[pd.DataFrame, list[str]]:
    frames, errors = [], []
    for nom in sorted(set(filieres)):
        df, err = get_maquette(token, nom)
        if err:
            errors.append(err)
        elif df is not None and not df.empty:
            frames.append(df)
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()), errors
