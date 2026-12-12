import base64
import json

from dash import html, dcc, dash_table, ctx, no_update
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

import app_tools
import app15_etudiants_tools

# Modèle téléchargeable du fichier JSON standardisé (schema_version 1.0)
TEMPLATE = {
    "schema_version": "1.0",
    "promo": "IDU FISE 4 Annecy",
    "etudiants": [
        {"nom": "Dupont", "prenom": "Alice", "mail": "alice.dupont@etu.univ-smb.fr"},
        {"nom": "Martin", "prenom": "Bob", "mail": "bob.martin@etu.univ-smb.fr",
         "promo": "SEA FISE 3 Annecy"},
    ],
}
PREVIEW_KEYS = ("nom", "prenom", "mail", "id_promo", "promo")


#################################
# Helpers
#################################

def get_promo_options(token):
    df = app_tools.get_promos(token)
    if df.empty:
        return []
    options = [{'label': row['promo'], 'value': int(row['id_promo'])} for _, row in df.iterrows()]
    return sorted(options, key=lambda o: o['label'])


def rows_table(rows):
    return dash_table.DataTable(
        columns=[{"name": "Ligne", "id": "ligne"}, {"name": "Mail", "id": "mail"}, {"name": "Message", "id": "message"}],
        data=[{"ligne": r["index"] + 1, "mail": r["mail"], "message": r["message"]}
              for r in rows],
        page_size=10,
        style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto"},
    )


def render_report(report):
    total, errors, skipped = report["total"], report["errors"], report["skipped"]
    if report["dry_run"]:
        head = (f"Simulation : {report['creatable']}/{total} étudiant(s) importable(s), "
                f"{len(skipped)} ignoré(s), {len(errors)} erreur(s). Rien n'a été écrit.")
        color = "warning" if errors else "info"
    elif report["committed"]:
        head = f"{report['created']} étudiant(s) créé(s), {len(skipped)} ignoré(s)."
        color = "success"
    else:
        head = f"Import annulé, aucune écriture : {len(errors)} erreur(s) sur {total}." if errors \
            else "Rien à créer."
        color = "danger" if errors else "info"

    parts = [dbc.Alert(head, color=color)]
    if errors:
        parts += [html.H5("Erreurs"), rows_table(errors)]
    if skipped:
        parts += [html.H5("Ignorés"), rows_table(skipped)]
    return html.Div(parts)


def render_errors(messages):
    return dbc.Alert([html.Div(m) for m in messages], color="danger")


#################################
# Logique des callbacks (fonctions simples, testables sans Dash)
#################################

def handle_upload(contents, filename):
    """-> (payload, lignes d'aperçu, message)"""
    try:
        data = json.loads(base64.b64decode(contents.split(",", 1)[1]).decode("utf-8-sig"))
    except ValueError as e:  # base64, UTF-8 et JSON héritent tous de ValueError
        return None, [], dbc.Alert(f"Fichier illisible : {e}", color="danger")

    if isinstance(data, list):  # tolère une liste nue
        data = {"etudiants": data}
    if not isinstance(data, dict) or not isinstance(data.get("etudiants"), list) or not data["etudiants"]:
        return None, [], dbc.Alert('Format invalide : objet JSON avec une liste non vide "etudiants" attendu.',
                                   color="danger")

    preview = [{"ligne": i + 1, **{k: s.get(k) for k in PREVIEW_KEYS}}
               for i, s in enumerate(data["etudiants"]) if isinstance(s, dict)]
    return data, preview, dbc.Alert(f"{filename} : {len(data['etudiants'])} étudiant(s) lu(s).", color="secondary")


def handle_import(token, payload, default_promo, skip_existing, dry_run):
    if not payload:
        return dbc.Alert("Chargez d'abord un fichier JSON valide.", color="danger")

    body = dict(payload)
    if default_promo is not None:  # le choix explicite de l'interface remplace la promo du fichier
        body["id_promo"] = default_promo
        body.pop("promo", None)

    report, errors = app15_etudiants_tools.import_students(token, body, dry_run, bool(skip_existing))
    return render_errors(errors) if errors else render_report(report)


def handle_add_single(token, nom, prenom, mail, id_promo):
    """-> (message, vider_les_champs)"""
    if not all([nom, prenom, mail]) or id_promo is None:
        return dbc.Alert("Nom, prénom, mail et promotion sont obligatoires.", color="danger"), False

    report, errors = app15_etudiants_tools.add_student(token, nom, prenom, mail, id_promo)
    if errors:
        return render_errors(errors), False
    if report["committed"]:
        return dbc.Alert(f"{prenom} {nom} créé(e).", color="success"), True
    return render_errors([e["message"] for e in report["errors"]] or ["Étudiant non créé."]), False


#################################
# Layout
#################################

def _field(label, component):
    return dbc.Row([dbc.Label(label, width=2), dbc.Col(component, width=8)], className="mb-3")


app15_administratif_layout = html.Div(children=[
    html.H1(children='Gestion des étudiants'),
    dcc.Store(id='app15_payload'),
    dcc.Download(id='app15_download'),
    dbc.Tabs([
        dbc.Tab(label="Ajout unitaire", tab_id="app15_tab_single", children=html.Div([
            html.Br(),
            _field("Nom", dbc.Input(id="app15_nom", placeholder="Nom")),
            _field("Prénom", dbc.Input(id="app15_prenom", placeholder="Prénom")),
            _field("Mail", dbc.Input(id="app15_mail", type="email", placeholder="Mail")),
            _field("Promotion", dcc.Dropdown(id="app15_promo_single", options=[], placeholder="Sélectionnez une promotion")),
            dbc.Row([dbc.Button("Ajouter l'étudiant", id="app15_btn_single", color="primary", outline=True)], className="mb-3"),
            html.Div(id="app15_single_result"),
        ])),
        dbc.Tab(label="Import JSON", tab_id="app15_tab_import", children=html.Div([
            html.Br(),
            dbc.Button("Télécharger le modèle JSON", id="app15_btn_template", color="secondary", outline=True),
            dcc.Upload(id="app15_upload",
                       children=html.Div("Glisser-déposer ou cliquer pour choisir un fichier .json"),
                       style={"border": "2px dashed #aaa", "borderRadius": "8px", "padding": "20px",
                              "textAlign": "center", "margin": "12px 0", "cursor": "pointer"}),
            html.Div(id="app15_upload_msg"),
            dash_table.DataTable(id="app15_preview", page_size=8,
                                 columns=[{"name": c, "id": c} for c in ("ligne",) + PREVIEW_KEYS],
                                 style_cell={"textAlign": "left"}),
            html.Br(),
            _field("Promotion par défaut", dcc.Dropdown(
                id="app15_promo_import", options=[], clearable=True,
                placeholder="Facultatif : remplace la promotion indiquée dans le fichier")),
            dbc.Switch(id="app15_skip_existing", label="Ignorer les étudiants déjà existants", value=False,
                       className="mb-3"),
            dbc.Button("Simuler (aucune écriture)", id="app15_btn_check", color="primary", outline=True,
                       className="me-2"),
            html.Div(style={"display": "inline-block"}, children=dcc.ConfirmDialogProvider(
                id="app15_confirm_import",
                message="Créer en base les étudiants du fichier ? Tout est annulé si une ligne est en erreur.",
                children=dbc.Button("Importer", id="app15_btn_import", color="primary"))),
            html.Br(), html.Br(),
            html.Div(id="app15_import_result"),
        ])),
    ], active_tab="app15_tab_single"),
])


#################################
# CallBack
#################################

def register_callbacks(app):
    @app.callback(
        Output('app15_promo_single', 'options'),
        Output('app15_promo_import', 'options'),
        Input('user_id', 'data'),
        State('token', 'data'),
    )
    def update_options(user_id, token):
        options = get_promo_options(token)
        return options, options

    @app.callback(
        Output('app15_payload', 'data'),
        Output('app15_preview', 'data'),
        Output('app15_upload_msg', 'children'),
        Input('app15_upload', 'contents'),
        State('app15_upload', 'filename'),
        prevent_initial_call=True,
    )
    def cb_upload(contents, filename):
        if not contents:
            raise PreventUpdate
        return handle_upload(contents, filename)

    @app.callback(
        Output('app15_import_result', 'children'),
        Input('app15_btn_check', 'n_clicks'),
        Input('app15_confirm_import', 'submit_n_clicks'),
        State('app15_payload', 'data'),
        State('app15_promo_import', 'value'),
        State('app15_skip_existing', 'value'),
        State('token', 'data'),
        prevent_initial_call=True,
        running=[(Output('app15_btn_check', 'disabled'), True, False)],
    )
    def cb_import(check_clicks, confirm_clicks, payload, default_promo, skip_existing, token):
        if ctx.triggered_id not in ('app15_btn_check', 'app15_confirm_import'):
            raise PreventUpdate
        dry_run = ctx.triggered_id == 'app15_btn_check'
        return handle_import(token, payload, default_promo, skip_existing, dry_run)

    @app.callback(
        Output('app15_single_result', 'children'),
        Output('app15_nom', 'value'),
        Output('app15_prenom', 'value'),
        Output('app15_mail', 'value'),
        Input('app15_btn_single', 'n_clicks'),
        State('app15_nom', 'value'),
        State('app15_prenom', 'value'),
        State('app15_mail', 'value'),
        State('app15_promo_single', 'value'),
        State('token', 'data'),
        prevent_initial_call=True,
        running=[(Output('app15_btn_single', 'disabled'), True, False)],
    )
    def cb_add_single(n_clicks, nom, prenom, mail, id_promo, token):
        message, clear = handle_add_single(token, nom, prenom, mail, id_promo)
        if clear:  # succès : on vide les champs, la promotion reste sélectionnée
            return message, "", "", ""
        return message, no_update, no_update, no_update

    @app.callback(
        Output('app15_download', 'data'),
        Input('app15_btn_template', 'n_clicks'),
        prevent_initial_call=True,
    )
    def cb_template(n_clicks):
        return dcc.send_string(json.dumps(TEMPLATE, indent=2, ensure_ascii=False),
                               "modele_import_etudiants.json")