"""Le responsable d'un module saisit le coefficient de ses évaluations."""

import json

from dash import no_update
from dash.dependencies import Input, Output, State
from requests import RequestException

import app_tools
from identity import SESSION_READY_INPUT, current_identity, current_token
from .coefficient_form import (
    coefficient_form,
    coefficient_label,
    parse_coefficient,
    save_coefficient,
)

coefficients_layout = coefficient_form(
    "coefficient_evaluation", "Coefficients des évaluations", "Évaluation"
)


def get_assessments(token, id_enseignant):
    return app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(
            f"/evaluations/classical/enseignants/{id_enseignant}/assessments"
        ),
        token=token,
    )


def assessment_option(row) -> dict:
    target = [int(row["id_module"]), int(row["id_evaluation_type"]), str(row["date"])]
    label = (
        f"{row['code_module']} {row['nom']}, {row['evaluation_name']} du {str(row['date'])[:10]} "
        f"({coefficient_label(row['coefficient'])})"
    )
    return {"label": label, "value": json.dumps(target)}


def register_callbacks(app):

    @app.callback(
        Output("coefficient_evaluation_cible", "options"),
        SESSION_READY_INPUT,
        Input("coefficient_evaluation_message", "children"),
    )
    def update_assessment_options(_session_ready, _saved):
        token, id_enseignant, _ = current_identity()
        if not id_enseignant or not token:
            return []
        try:
            assessments = get_assessments(token, id_enseignant)
        except RequestException:
            return []
        return [assessment_option(row) for _, row in assessments.iterrows()]

    @app.callback(
        Output("coefficient_evaluation_message", "children"),
        Input("coefficient_evaluation_enregistrer", "n_clicks"),
        State("coefficient_evaluation_cible", "value"),
        State("coefficient_evaluation_valeur", "value"),
        prevent_initial_call=True,
    )
    def save_assessment_coefficient(_clicks, target, typed):
        token = current_token()
        if not target or not token:
            return no_update
        id_module, id_evaluation_type, date = json.loads(target)
        body = {
            "id_evaluation_type": id_evaluation_type,
            "date": date,
            "coefficient": parse_coefficient(typed),
        }
        return save_coefficient(token, f"/modules/{id_module}/assessments/coefficient", body)
