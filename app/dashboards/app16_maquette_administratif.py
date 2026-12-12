"""
Comparer un fichier JSON de maquette avec la maquette définie dans Learnagement.

Accès : la page s'affiche pour tous, mais le backend (GET /filieres/{nom_filiere}/maquette)
ne renvoie la maquette qu'au rôle « responsable_etudes » et aux responsables de la filière.
"""
import json

import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, dash_table
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

import app16_maquette_tools as tools

# Couleurs de statut (jamais seules : le libellé de l'état est toujours affiché)
ETAT_COLORS = {
    tools.IDENTIQUE: "#0aac23",
    tools.MODIFIE: "#fbb315",
    tools.ABSENT_BASE: "#dc3c3d",
    tools.ABSENT_FICHIER: "#f18a59",
}
ETAT_ICONS = {tools.IDENTIQUE: "✓", tools.MODIFIE: "≠", tools.ABSENT_BASE: "＋", tools.ABSENT_FICHIER: "－"}

TEMPLATE = [
    {"filiere": "IDU", "statut": "FISE", "annee": 3, "ue": "UE503 Sciences de l'ingénieur IDU1",
     "module": "Graphes et Récursivité (INFO532_IDU)", "cm": 12, "td": 12, "tp": 16},
]

TABLE_COLUMNS = [
    ("État", "etat"), ("Écarts", "ecarts"), ("Statut", "statut"), ("Année", "annee"),
    ("Code", "code_module"), ("UE fichier", "ue_fichier"), ("UE base", "ue_base"),
    ("Nom fichier", "nom_fichier"), ("Nom base", "nom_base"),
    ("CM fichier", "cm_fichier"), ("CM base", "cm_base"),
    ("TD fichier", "td_fichier"), ("TD base", "td_base"),
    ("TP fichier", "tp_fichier"), ("TP base", "tp_base"),
]


#################################
# Rendu
#################################

def _cell_highlight(label, columns):
    return [{"if": {"filter_query": f'{{ecarts}} contains "{label}"', "column_id": c},
             "backgroundColor": "#fff3cd", "fontWeight": "bold"} for c in columns]


STYLE_CONDITIONAL = (
    [{"if": {"filter_query": f'{{etat}} = "{e}"', "column_id": "etat"},
      "borderLeft": f"6px solid {c}"} for e, c in ETAT_COLORS.items()]
    + _cell_highlight("CM", ["cm_fichier", "cm_base"])
    + _cell_highlight("TD", ["td_fichier", "td_base"])
    + _cell_highlight("TP", ["tp_fichier", "tp_base"])
    + _cell_highlight("Nom module", ["nom_fichier", "nom_base"])
    + _cell_highlight("UE", ["ue_fichier", "ue_base"])   # « Code UE » et « Nom UE »
)


def kpi_row(result: pd.DataFrame):
    counts = result["etat"].value_counts() if not result.empty else {}
    cards = []
    for etat in tools.ETATS:
        cards.append(dbc.Col(dbc.Card(dbc.CardBody([
            html.Div(f"{ETAT_ICONS[etat]} {etat}", className="text-muted",
                     style={"borderLeft": f"4px solid {ETAT_COLORS[etat]}", "paddingLeft": "6px"}),
            html.H3(int(counts.get(etat, 0)), className="mb-0"),
        ])), md=3))
    return dbc.Row(cards, className="mb-3")


def summary_figure(result: pd.DataFrame):
    """Barres empilées horizontales : une barre par promo, segments par état."""
    s = tools.summary(result)
    fig = go.Figure()
    promos = sorted(s["promo"].unique(), reverse=True)  # lecture de haut en bas
    for etat in tools.ETATS:
        part = s[s["etat"] == etat].set_index("promo")["n"].reindex(promos).fillna(0)
        fig.add_bar(
            y=promos, x=part.values, name=f"{ETAT_ICONS[etat]} {etat}", orientation="h",
            marker={"color": ETAT_COLORS[etat], "line": {"color": "#ffffff", "width": 2}},
            hovertemplate="%{y}<br>" + etat + " : %{x} module(s)<extra></extra>",
        )
    fig.update_layout(
        barmode="stack", height=80 + 40 * max(len(promos), 1),
        margin={"l": 10, "r": 10, "t": 10, "b": 30},
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0, "traceorder": "normal"},
        plot_bgcolor="#ffffff",
        xaxis={"title": "Modules", "gridcolor": "#e7e7e7", "zeroline": False},
        yaxis={"title": None},
    )
    return fig


def _records(df: pd.DataFrame) -> list[dict]:
    """NaN -> None pour une sérialisation JSON propre."""
    return df.astype(object).where(df.notna(), None).to_dict("records")


def render_result(result: pd.DataFrame, errors: list[str]):
    parts = []
    if errors:
        parts.append(dbc.Alert([html.Div(e) for e in errors], color="danger"))
    if result.empty:
        return html.Div(parts or [dbc.Alert("Aucune donnée à comparer.", color="info")])
    parts += [
        kpi_row(result),
        dcc.Graph(figure=summary_figure(result), config={"displayModeBar": False}),
        html.Small("null et 0 h sont considérés comme égaux. Seules les promos (filière, statut, année) "
                   "présentes dans le fichier sont comparées.", className="text-muted"),
        dash_table.DataTable(
            id="app16_table",
            columns=[{"name": n, "id": i} for n, i in TABLE_COLUMNS],
            data=_records(result),
            filter_action="native", sort_action="native", page_size=25,
            export_format="csv",
            style_table={"overflowX": "auto"},
            style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto",
                        "maxWidth": "260px", "fontSize": "0.85rem"},
            style_header={"fontWeight": "bold"},
            style_data_conditional=STYLE_CONDITIONAL,
        ),
    ]
    return html.Div(parts)


#################################
# Logique des callbacks (fonctions simples, testables sans Dash)
#################################

def handle_upload(contents, filename):
    """-> (fichier normalisé en records | None, message)"""
    try:
        data = tools.decode_upload(contents)
    except ValueError as e:
        return None, dbc.Alert(f"Fichier illisible : {e}", color="danger")
    df, errors = tools.parse_file(data)
    if errors:
        return None, dbc.Alert([html.Div(e) for e in errors[:20]], color="danger")
    filieres = ", ".join(sorted(df["filiere"].unique()))
    return _records(df), dbc.Alert(f"{filename} : {len(df)} module(s) lu(s), filière(s) {filieres}.",
                                   color="secondary")


def handle_compare(token, records, statuts, annees, etats):
    if not records:
        return dbc.Alert("Chargez d'abord un fichier JSON valide.", color="danger")
    file_df = pd.DataFrame(records)
    if statuts:
        file_df = file_df[file_df["statut"].isin(statuts)]
    if annees:
        file_df = file_df[file_df["annee"].isin(annees)]
    db_df, errors = tools.load_maquettes(token, file_df["filiere"].unique())
    # filière refusée ou en erreur : on ne la compare pas (sinon tout serait « absent de la base »)
    if errors and not db_df.empty:
        file_df = file_df[file_df["filiere"].isin(db_df["filiere"].unique())]
    elif errors:
        return render_result(pd.DataFrame(), errors)
    result = tools.compare(file_df, db_df)
    if etats:
        result = result[result["etat"].isin(etats)]
    return render_result(result, errors)


#################################
# Layout
#################################

app16_administratif_layout = html.Div(children=[
    html.H1(children="Maquette : fichier vs Learnagement"),
    html.P("Chargez un export JSON de maquette (une entrée par module) pour le comparer à la maquette "
           "en base. Accessible au responsable des études et aux responsables de filière."),
    dcc.Store(id="app16_file"),
    dcc.Download(id="app16_download"),
    dbc.Button("Télécharger un exemple JSON", id="app16_btn_template", color="secondary", outline=True),
    dcc.Upload(id="app16_upload",
               children=html.Div("Glisser-déposer ou cliquer pour choisir un fichier .json"),
               style={"border": "2px dashed #aaa", "borderRadius": "8px", "padding": "20px",
                      "textAlign": "center", "margin": "12px 0", "cursor": "pointer"}),
    html.Div(id="app16_upload_msg"),
    dbc.Row([
        dbc.Col(dcc.Dropdown(id="app16_statut", multi=True, placeholder="Statut (tous)"), md=3),
        dbc.Col(dcc.Dropdown(id="app16_annee", multi=True, placeholder="Année (toutes)"), md=3),
        dbc.Col(dcc.Dropdown(id="app16_etat", multi=True, placeholder="État (tous)",
                             options=[{"label": f"{ETAT_ICONS[e]} {e}", "value": e} for e in tools.ETATS]),
                md=4),
        dbc.Col(dbc.Button("Comparer", id="app16_btn_compare", color="primary"), md=2),
    ], className="mb-3"),
    dcc.Loading(html.Div(id="app16_result")),
])


#################################
# CallBack
#################################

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
        State("token", "data"),
        prevent_initial_call=True,
        running=[(Output("app16_btn_compare", "disabled"), True, False)],
    )
    def cb_compare(n_clicks, records, statuts, annees, etats, token):
        return handle_compare(token, records, statuts, annees, etats)

    @app.callback(
        Output("app16_download", "data"),
        Input("app16_btn_template", "n_clicks"),
        prevent_initial_call=True,
    )
    def cb_template(n_clicks):
        return dcc.send_string(json.dumps(TEMPLATE, indent=2, ensure_ascii=False), "exemple_maquette.json")
