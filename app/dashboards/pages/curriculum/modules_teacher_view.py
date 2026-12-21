from dash import html, dcc, Input, State, Output
import dash_bootstrap_components as dbc
import pandas as pd
from requests import RequestException

import app_tools
from . import modules_data as modules_tools

teacher_view_layout = html.Div(
    [
        html.H1(children="Modules et intervenants"),
        dcc.Dropdown(
            id="filtre_semestre",
            options=[{"label": "Tous les semestres", "value": "all"}],
            value="all",  # Valeur par défaut
        ),
        html.Div(
            [
                html.Br(),
                html.Label("Mes modules :"),
                html.Div(id="modules_div"),
                html.Br(),
            ]
        ),
        html.Div(
            [
                html.Br(),
                html.Label("Résumé de mes intervenants :"),
                html.Div(id="intervenants_div"),
                html.Br(),
            ]
        ),
        html.Div(
            [
                html.Br(),
                html.Label("Résumé de mes interventions :"),
                html.Div(id="interventions_summary_div"),
                html.Br(),
            ]
        ),
        html.Div(
            [
                html.Br(),
                html.Label("Détail de mes interventions :"),
                html.Div(id="interventions_div"),
                html.Br(),
            ]
        ),
    ]
)


################################################
# CallBack
#
def _has_columns(df, cols: list[str] | set[str]) -> bool:
    return isinstance(df, pd.DataFrame) and not df.empty and set(cols).issubset(df.columns)


def register_callbacks_view(app):

    #
    # Display Modules et Intervenants
    #

    # Remplissage des valeurs du filtre par semestre selon l'utilisateur
    @app.callback(
        Output("filtre_semestre", "options"),
        Input("user_id", "data"),
        State("token", "data"),
    )
    def update_options(user_id, token):
        options = [{"label": "Tous les semestres", "value": "all"}]
        try:
            df = modules_tools.get_moduleByEnseignantId(token, user_id)
        except RequestException:
            return options
        if not _has_columns(df, ["semestre"]):
            return options
        return options + [{"label": s, "value": s} for s in df["semestre"].drop_duplicates()]

    # Création de la table des modules selon l'utilisateur et le semestre sélectionné
    @app.callback(
        Output("modules_div", "children"),
        State("user_id", "data"),
        Input("filtre_semestre", "value"),
        State("token", "data"),
    )
    def update_table_modules(user_id, selected_semestre, token):
        cols = [
            "code_module", "nom_module", "semestre",
            "hCM", "hTD", "hTP", "hPROJ", "hPersonnelle", "commentaire",
        ]  # fmt: skip
        try:
            df = modules_tools.get_moduleByEnseignantId(token, user_id)
        except RequestException as exc:
            return [html.Div(app_tools.api_error_message(exc), className="alert alert-danger")]
        if not _has_columns(df, cols):
            return [html.P("Aucune donnée")]
        df = df[cols].drop_duplicates()
        if selected_semestre != "all":
            df = df[df["semestre"] == selected_semestre]
        if df.empty:
            return [html.P("Aucune donnée")]
        return [dbc.Table.from_dataframe(df, striped=True, bordered=True, hover=True)]

    # Création de la table des intervenants selon l'utilisateur et le semestre sélectionné
    @app.callback(
        Output("intervenants_div", "children"),
        State("user_id", "data"),
        Input("filtre_semestre", "value"),
        State("token", "data"),
    )
    def update_table_intervenants(user_id, selected_semestre, token):
        try:
            df = modules_tools.get_moduleByEnseignantId(token, user_id)
        except RequestException as exc:
            return [html.Div(app_tools.api_error_message(exc), className="alert alert-danger")]
        cols = ["code_module", "nom_module", "semestre", "nom"]
        if not _has_columns(df, cols):
            return [html.P("Aucune donnée")]
        df = df[cols].drop_duplicates().replace([None], [""], regex=True)
        if selected_semestre != "all":
            df = df[df["semestre"] == selected_semestre]
        if df.empty:
            return [html.P("Aucune donnée")]
        try:
            df = (
                df.groupby(["code_module", "nom_module"])["nom"]
                .apply(",".join)
                .to_frame()
                .reset_index(level=[0, 1])
            )
        except TypeError:
            df = pd.DataFrame(columns=["code_module", "nom_module", "nom"])
        return [dbc.Table.from_dataframe(df, striped=True, bordered=True, hover=True)]

    # Création de la table résumée des interventions selon l'utilisateur et le semestre sélectionné

    @app.callback(
        Output("interventions_summary_div", "children"),
        State("user_id", "data"),
        Input("filtre_semestre", "value"),
        State("token", "data"),
    )
    def update_table_interventions_summary(user_id, selected_semestre, token):
        cols = [
            "semestre", "code_module", "nom_module", "nom_groupe",
            "type", "numero_ordre", "duree_h",
        ]  # fmt: skip
        try:
            df = modules_tools.get_moduleByIntervenantId(token, user_id)
        except RequestException as exc:
            return [html.Div(app_tools.api_error_message(exc), className="alert alert-danger")]
        if not _has_columns(df, cols):
            return [html.P("Aucune donnée"), html.Label("Total face à face : 0h")]
        df = (
            df[cols]
            .drop_duplicates()
            .replace([None], [""], regex=True)
            .sort_values(by=["semestre", "code_module"])
        )
        if selected_semestre != "all":
            df = df[df["semestre"] == selected_semestre]
        if df.empty:
            return [html.P("Aucune donnée"), html.Label("Total face à face : 0h")]

        dfs = df[["type", "duree_h"]].groupby("type").sum().reset_index()
        table_interventions_summary = dbc.Table.from_dataframe(
            dfs, striped=True, bordered=True, hover=True
        )
        return [
            table_interventions_summary,
            html.Label(f"Total face à face : {df['duree_h'].sum()}h"),
        ]

    # Création de la table des interventions selon l'utilisateur et le semestre sélectionné

    @app.callback(
        Output("interventions_div", "children"),
        State("user_id", "data"),
        Input("filtre_semestre", "value"),
        State("token", "data"),
    )
    def update_table_interventions(user_id, selected_semestre, token):
        cols = [
            "semestre", "code_module", "nom_module", "nom_groupe",
            "type", "numero_ordre", "duree_h",
        ]  # fmt: skip
        try:
            df = modules_tools.get_moduleByIntervenantId(token, user_id)
        except RequestException as exc:
            return [html.Div(app_tools.api_error_message(exc), className="alert alert-danger")]
        if not _has_columns(df, cols):
            return [html.P("Aucune donnée")]
        df = (
            df[cols]
            .drop_duplicates()
            .replace([None], [""], regex=True)
            .sort_values(by=["semestre", "code_module"])
        )
        if selected_semestre != "all":
            df = df[df["semestre"] == selected_semestre]
        if df.empty:
            return [html.P("Aucune donnée")]
        return [dbc.Table.from_dataframe(df, striped=True, bordered=True, hover=True)]
