"""La scolarité saisit le coefficient d'un module dans une UE (page MCCC)."""

import json

from dash import no_update
from dash.dependencies import Input, Output, State
from requests import RequestException

import app_tools
from identity import current_token
from pages.grades.coefficient_form import (
    coefficient_form,
    coefficient_label,
    parse_coefficient,
    save_coefficient,
)

module_coefficients_layout = coefficient_form(
    "coefficient_module", "Coefficients des modules dans les UE", "Module dans une UE"
)


def get_module_coefficients(token):
    return app_tools.get_endpoint(
        url=app_tools.get_python_backend_url("/learning-units/module-coefficients"), token=token
    )


def module_option(row) -> dict:
    label = (
        f"{row['learning_unit_code']} {row['learning_unit_name']} : {row['code_module']} "
        f"{row['nom']} ({coefficient_label(row['coefficient'])})"
    )
    target = [int(row["id_module"]), int(row["id_learning_unit"])]
    return {"label": label, "value": json.dumps(target)}


def register_callbacks(app):

    @app.callback(
        Output("coefficient_module_cible", "options"),
        Input("fake", "value"),
        Input("coefficient_module_message", "children"),
    )
    def update_module_options(_page, _saved):
        token = current_token()
        if not token:
            return []
        try:
            links = get_module_coefficients(token)
        except RequestException:
            return []
        return [module_option(row) for _, row in links.iterrows()]

    @app.callback(
        Output("coefficient_module_message", "children"),
        Input("coefficient_module_enregistrer", "n_clicks"),
        State("coefficient_module_cible", "value"),
        State("coefficient_module_valeur", "value"),
        prevent_initial_call=True,
    )
    def save_module_coefficient(_clicks, target, typed):
        token = current_token()
        if not target or not token:
            return no_update
        id_module, id_learning_unit = json.loads(target)
        endpoint = f"/modules/{id_module}/learning-units/{id_learning_unit}/coefficient"
        return save_coefficient(token, endpoint, {"coefficient": parse_coefficient(typed)})
