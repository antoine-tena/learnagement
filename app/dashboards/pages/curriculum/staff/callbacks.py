"""Maquette vs fichier : les callbacks Dash."""

import json

import pandas as pd
from dash import dcc
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate


from .rendering import TEMPLATE, handle_compare, handle_upload
from identity import current_token


def register_callbacks(app):
    @app.callback(
        Output("app16_file", "data"),
        Output("app16_upload_msg", "children"),
        Output("app16_statut", "options"),
        Output("app16_annee", "options"),
        Input("app16_upload", "contents"),
        State("app16_upload", "filename"),
        prevent_initial_call=True,
    )
    def cb_upload(contents, filename):
        if not contents:
            raise PreventUpdate
        records, message = handle_upload(contents, filename)
        if not records:
            return None, message, [], []
        df = pd.DataFrame(records)
        statuts = [{"label": s, "value": s} for s in sorted(df["statut"].unique())]
        annees = [{"label": str(a), "value": int(a)} for a in sorted(df["annee"].unique())]
        return records, message, statuts, annees

    @app.callback(
        Output("app16_result", "children"),
        Input("app16_btn_compare", "n_clicks"),
        State("app16_file", "data"),
        State("app16_statut", "value"),
        State("app16_annee", "value"),
        State("app16_etat", "value"),
        prevent_initial_call=True,
        running=[(Output("app16_btn_compare", "disabled"), True, False)],
    )
    def cb_compare(n_clicks, records, statuts, annees, etats):
        token = current_token()
        return handle_compare(token, records, statuts, annees, etats)

    @app.callback(
        Output("app16_download", "data"),
        Input("app16_btn_template", "n_clicks"),
        prevent_initial_call=True,
    )
    def cb_template(n_clicks):
        return dcc.send_string(
            json.dumps(TEMPLATE, indent=2, ensure_ascii=False), "exemple_maquette.json"
        )
