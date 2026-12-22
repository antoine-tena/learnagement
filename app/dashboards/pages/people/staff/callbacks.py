"""Ajout d'étudiants : les callbacks Dash."""

import json

from dash import dcc, ctx, no_update
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate


from .handlers import (
    TEMPLATE,
    get_promo_options,
    handle_add_single,
    handle_import,
    handle_upload,
)
from identity import SESSION_READY_INPUT, current_token


def register_callbacks(app):
    @app.callback(
        Output("app15_promo_single", "options"),
        Output("app15_promo_import", "options"),
        SESSION_READY_INPUT,
    )
    def update_options(_session_ready):
        token = current_token()
        options = get_promo_options(token)
        return options, options

    @app.callback(
        Output("app15_payload", "data"),
        Output("app15_preview", "data"),
        Output("app15_upload_msg", "children"),
        Input("app15_upload", "contents"),
        State("app15_upload", "filename"),
        prevent_initial_call=True,
    )
    def cb_upload(contents, filename):
        if not contents:
            raise PreventUpdate
        return handle_upload(contents, filename)

    @app.callback(
        Output("app15_import_result", "children"),
        Input("app15_btn_check", "n_clicks"),
        Input("app15_confirm_import", "submit_n_clicks"),
        State("app15_payload", "data"),
        State("app15_promo_import", "value"),
        State("app15_skip_existing", "value"),
        prevent_initial_call=True,
        running=[(Output("app15_btn_check", "disabled"), True, False)],
    )
    def cb_import(check_clicks, confirm_clicks, payload, default_promo, skip_existing):
        token = current_token()
        if ctx.triggered_id not in ("app15_btn_check", "app15_confirm_import"):
            raise PreventUpdate
        dry_run = ctx.triggered_id == "app15_btn_check"
        return handle_import(token, payload, default_promo, skip_existing, dry_run)

    @app.callback(
        Output("app15_single_result", "children"),
        Output("app15_nom", "value"),
        Output("app15_prenom", "value"),
        Output("app15_mail", "value"),
        Input("app15_btn_single", "n_clicks"),
        State("app15_nom", "value"),
        State("app15_prenom", "value"),
        State("app15_mail", "value"),
        State("app15_promo_single", "value"),
        prevent_initial_call=True,
        running=[(Output("app15_btn_single", "disabled"), True, False)],
    )
    def cb_add_single(n_clicks, nom, prenom, mail, id_promo):
        token = current_token()
        message, clear = handle_add_single(token, nom, prenom, mail, id_promo)
        if clear:  # succès : on vide les champs, la promotion reste sélectionnée
            return message, "", "", ""
        return message, no_update, no_update, no_update

    @app.callback(
        Output("app15_download", "data"),
        Input("app15_btn_template", "n_clicks"),
        prevent_initial_call=True,
    )
    def cb_template(n_clicks):
        return dcc.send_string(
            json.dumps(TEMPLATE, indent=2, ensure_ascii=False), "modele_import_etudiants.json"
        )
