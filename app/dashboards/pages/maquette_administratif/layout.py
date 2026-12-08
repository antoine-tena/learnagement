"""Maquette vs fichier : la mise en page."""

from dash import html, dcc
import dash_bootstrap_components as dbc

from pages import maquette_tools as tools

from .rendering import ETAT_ICONS


app16_administratif_layout = html.Div(
    children=[
        html.H1(children="Maquette : fichier vs Learnagement"),
        html.P(
            "Chargez un export JSON de maquette (une entrée par module) pour le comparer à la maquette "
            "en base. Accessible au responsable des études et aux responsables de filière."
        ),
        dcc.Store(id="app16_file"),
        dcc.Download(id="app16_download"),
        dbc.Button(
            "Télécharger un exemple JSON", id="app16_btn_template", color="secondary", outline=True
        ),
        dcc.Upload(
            id="app16_upload",
            children=html.Div("Glisser-déposer ou cliquer pour choisir un fichier .json"),
            style={
                "border": "2px dashed #aaa",
                "borderRadius": "8px",
                "padding": "20px",
                "textAlign": "center",
                "margin": "12px 0",
                "cursor": "pointer",
            },
        ),
        html.Div(id="app16_upload_msg"),
        dbc.Row(
            [
                dbc.Col(
                    dcc.Dropdown(id="app16_statut", multi=True, placeholder="Statut (tous)"), md=3
                ),
                dbc.Col(
                    dcc.Dropdown(id="app16_annee", multi=True, placeholder="Année (toutes)"), md=3
                ),
                dbc.Col(
                    dcc.Dropdown(
                        id="app16_etat",
                        multi=True,
                        placeholder="État (tous)",
                        options=[
                            {"label": f"{ETAT_ICONS[e]} {e}", "value": e} for e in tools.ETATS
                        ],
                    ),
                    md=4,
                ),
                dbc.Col(dbc.Button("Comparer", id="app16_btn_compare", color="primary"), md=2),
            ],
            className="mb-3",
        ),
        dcc.Loading(html.Div(id="app16_result")),
    ]
)
