from dash import Input, Output, html
import dash_bootstrap_components as dbc
import pandas as pd
from requests import RequestException

from app_tools import api_error_message, get_endpoint, get_python_backend_url
from identity import SESSION_READY_INPUT, current_token

apc_layout = html.Div(
    [
        html.H2(
            "Vue d'ensemble de Polytech Annecy",
            style={
                "textAlign": "center",
                "color": "#1f3c88",
                "marginBottom": "30px",
                "fontSize": "32px",
                "fontWeight": "bold",
            },
        ),
        html.Div(
            [
                html.Div(
                    [
                        html.H4(
                            "APPRENTISSAGES CRITIQUES",
                            style={
                                "fontSize": "16px",
                                "color": "#555",
                                "marginBottom": "12px",
                                "textTransform": "uppercase",
                            },
                        ),
                        html.H2(
                            id="card_apprentissages",
                            style={
                                "fontSize": "38px",
                                "color": "#1f3c88",
                                "margin": "12px 0",
                                "fontWeight": "bold",
                            },
                        ),
                    ],
                    style={
                        "backgroundColor": "white",
                        "borderRadius": "16px",
                        "padding": "25px",
                        "width": "250px",
                        "minHeight": "180px",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.12)",
                        "textAlign": "center",
                    },
                ),
                html.Div(
                    [
                        html.H4(
                            " NOMBRE TOTALE DE COMPÉTENCES",
                            style={
                                "fontSize": "16px",
                                "color": "#555",
                                "marginBottom": "12px",
                                "textTransform": "uppercase",
                            },
                        ),
                        html.H2(
                            id="card_competences",
                            style={
                                "fontSize": "38px",
                                "color": "#1f3c88",
                                "margin": "12px 0",
                                "fontWeight": "bold",
                            },
                        ),
                    ],
                    style={
                        "backgroundColor": "white",
                        "borderRadius": "16px",
                        "padding": "25px",
                        "width": "250px",
                        "minHeight": "180px",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.12)",
                        "textAlign": "center",
                    },
                ),
                html.Div(
                    [
                        html.H4(
                            " NOMBRE TOTALE DE MODULES",
                            style={
                                "fontSize": "16px",
                                "color": "#555",
                                "marginBottom": "12px",
                                "textTransform": "uppercase",
                            },
                        ),
                        html.H2(
                            id="card_modules",
                            style={
                                "fontSize": "38px",
                                "color": "#1f3c88",
                                "margin": "12px 0",
                                "fontWeight": "bold",
                            },
                        ),
                        html.P(
                            "",
                            style={
                                "fontSize": "14px",
                                "color": "#777",
                                "marginTop": "10px",
                            },
                        ),
                    ],
                    style={
                        "backgroundColor": "white",
                        "borderRadius": "16px",
                        "padding": "25px",
                        "width": "250px",
                        "minHeight": "180px",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.12)",
                        "textAlign": "center",
                    },
                ),
                html.Div(
                    [
                        html.H4(
                            "COMPOSANTES ESSENTIELLES",
                            style={
                                "fontSize": "16px",
                                "color": "#555",
                                "marginBottom": "12px",
                                "textTransform": "uppercase",
                            },
                        ),
                        html.H2(
                            id="card_composantes",
                            style={
                                "fontSize": "38px",
                                "color": "#1f3c88",
                                "margin": "12px 0",
                                "fontWeight": "bold",
                            },
                        ),
                    ],
                    style={
                        "backgroundColor": "white",
                        "borderRadius": "16px",
                        "padding": "25px",
                        "width": "250px",
                        "minHeight": "180px",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.12)",
                        "textAlign": "center",
                    },
                ),
            ],
            style={
                "display": "flex",
                "gap": "20px",
                "flexWrap": "wrap",
                "justifyContent": "center",
            },
        ),
    ],
    style={
        "padding": "30px",
        "backgroundColor": "#f4f6fb",
        "fontFamily": "Arial, sans-serif",
    },
)


def register_callbacks(app):

    @app.callback(
        Output("card_apprentissages", "children"),
        Output("card_competences", "children"),
        Output("card_modules", "children"),
        Output("card_composantes", "children"),
        SESSION_READY_INPUT,
    )
    def update_cards(_session_ready):
        token = current_token()
        url = get_python_backend_url("/acp_kpi/")
        try:
            data = get_endpoint(url, token)
        except RequestException as exc:
            return api_error_message(exc), "—", "—", "—"

        if data is None or (isinstance(data, pd.DataFrame) and data.empty) or not data:
            return "Aucune donnée", 0, 0, 0

        if not isinstance(data, dict):
            return "Aucune donnée", 0, 0, 0

        nb_comp = (data.get("nb_competences") or [{}])[0].get("nb_competences", 0)
        nb_mod = (data.get("nb_module") or [{}])[0].get("nb_module", 0)
        nb_ac = (data.get("nb_ac") or [{}])[0].get("nb_ac", 0)
        nb_compose = (data.get("nb_composante_essentielle") or [{}])[0].get(
            "nb_composante_essentielle", 0
        )
        return nb_ac, nb_comp, nb_mod, nb_compose
