import logging

from dotenv import load_dotenv
from requests import HTTPError, RequestException

import app_tools

load_dotenv()


def _error_messages(e: HTTPError) -> list[str]:
    """Messages lisibles à partir d'une HTTPError levée par app_tools.python_endpoint."""
    resp = e.response
    if resp is None or resp.status_code in (401, 403):
        return [str(e)]  # message déjà explicite côté app_tools

    try:
        detail = resp.json().get("detail")
    except ValueError:
        detail = None

    if resp.status_code == 422 and isinstance(detail, list):  # erreurs de validation Pydantic
        messages = []
        for err in detail:
            loc = list(err.get("loc", []))[1:]  # retire "body"
            msg = str(err.get("msg", "")).removeprefix("Value error, ")
            if len(loc) >= 2 and loc[0] == "etudiants" and isinstance(loc[1], int):
                messages.append(f"Ligne {loc[1] + 1} ({'.'.join(map(str, loc[2:]))}) : {msg}")
            else:
                messages.append(f"{'.'.join(map(str, loc))} : {msg}")
        return messages

    return [f"Erreur {resp.status_code} : {detail or resp.text[:200]}"]


def _post(token, endpoint, data) -> tuple[dict | None, list[str]]:
    """Retourne (rapport, erreurs). Un seul des deux est renseigné."""
    try:
        report = app_tools.post_endpoint(app_tools.get_python_backend_url(endpoint), data, token)
    except HTTPError as e:
        return None, _error_messages(e)
    except RequestException as e:
        logging.warning("Backend injoignable (%s)", type(e).__name__)
        return None, ["Backend injoignable."]
    if not isinstance(report, dict):  # app_tools renvoie un DataFrame vide si la réponse est vide
        return None, ["Réponse inattendue du backend."]
    return report, []


def add_student(token, nom, prenom, mail, id_promo):
    return _post(
        token,
        "/admin/etudiants/",
        {
            "nom": nom,
            "prenom": prenom,
            "mail": mail,
            "id_promo": id_promo,
        },
    )


def import_students(token, payload: dict, dry_run: bool, skip_existing: bool):
    """payload : contenu du fichier JSON standardisé (schema_version 1.0)."""
    return _post(
        token,
        "/admin/etudiants/import",
        {
            **payload,
            "dry_run": dry_run,
            "skip_existing": skip_existing,
        },
    )
