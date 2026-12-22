"""La saisie d'un coefficient : choisir sa cible, taper sa valeur, enregistrer."""

from dash import dcc, html
from requests import RequestException
from requests.exceptions import HTTPError

import app_tools

INVALID_COEFFICIENT_MESSAGE = (
    "Le coefficient est un nombre strictement positif, à deux décimales au plus."
)


def coefficient_form(prefix: str, title: str, placeholder: str) -> html.Div:
    return html.Div(
        [
            html.H3(title),
            dcc.Dropdown(id=f"{prefix}_cible", options=[], placeholder=placeholder),
            # Saisie en texte : un champ numérique enverrait un flottant.
            dcc.Input(id=f"{prefix}_valeur", type="text", placeholder="Coefficient, vide : aucun"),
            html.Button("Enregistrer", id=f"{prefix}_enregistrer"),
            html.Div(id=f"{prefix}_message"),
        ]
    )


def coefficient_label(coefficient) -> str:
    """« coefficient 1.5 », ou « sans coefficient » ; pandas écrit NaN pour l'absent."""
    if coefficient is None or coefficient != coefficient:
        return "sans coefficient"
    return f"coefficient {coefficient:g}"


def parse_coefficient(typed: str | None) -> str | None:
    """Le texte saisi, virgule admise ; `None` retire le coefficient. L'API le valide."""
    cleaned = (typed or "").strip().replace(",", ".")
    return cleaned or None


def save_coefficient(token: str, endpoint: str, body: dict) -> str:
    """Envoie le coefficient et rend le message à afficher."""
    try:
        app_tools.patch_endpoint(app_tools.get_python_backend_url(endpoint), body, token)
    except HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 422:
            return INVALID_COEFFICIENT_MESSAGE
        return app_tools.api_error_message(exc)
    except RequestException as exc:
        return app_tools.api_error_message(exc)
    return "Coefficient enregistré."
