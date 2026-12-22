from dash import html, Output
import dash_bootstrap_components as dbc
from requests import RequestException

import app_tools
from . import data as absences_tools
from identity import SESSION_READY_INPUT, current_token


staff_layout = html.Div(
    [
        html.Div(
            [html.Label("Absences :"), html.Div(id="absences")], className="dropdown-container"
        ),  # Conteneur avec une classe pour l'ajouter au style CSS
    ]
)


def register_callbacks(app):
    @app.callback(
        Output("absences", "children"),
        SESSION_READY_INPUT,
    )
    def update_table_abs(
        _session_ready,
    ):
        token = current_token()
        try:
            df_abs = absences_tools.get_absences(token)
        except RequestException as exc:
            return [html.Div(app_tools.api_error_message(exc), className="alert alert-danger")]

        if df_abs is None or df_abs.empty:
            return [html.P("Aucune donnée")]

        table_absence = dbc.Table.from_dataframe(
            df_abs,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_absence]
