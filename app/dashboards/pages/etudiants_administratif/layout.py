"""Ajout d'étudiants : la mise en page."""

from dash import html, dcc, dash_table
import dash_bootstrap_components as dbc


from .handlers import PREVIEW_KEYS


def _field(label, component):
    return dbc.Row([dbc.Label(label, width=2), dbc.Col(component, width=8)], className="mb-3")


app15_administratif_layout = html.Div(
    children=[
        html.H1(children="Gestion des étudiants"),
        dcc.Store(id="app15_payload"),
        dcc.Download(id="app15_download"),
        dbc.Tabs(
            [
                dbc.Tab(
                    label="Ajout unitaire",
                    tab_id="app15_tab_single",
                    children=html.Div(
                        [
                            html.Br(),
                            _field("Nom", dbc.Input(id="app15_nom", placeholder="Nom")),
                            _field("Prénom", dbc.Input(id="app15_prenom", placeholder="Prénom")),
                            _field(
                                "Mail", dbc.Input(id="app15_mail", type="email", placeholder="Mail")
                            ),
                            _field(
                                "Promotion",
                                dcc.Dropdown(
                                    id="app15_promo_single",
                                    options=[],
                                    placeholder="Sélectionnez une promotion",
                                ),
                            ),
                            dbc.Row(
                                [
                                    dbc.Button(
                                        "Ajouter l'étudiant",
                                        id="app15_btn_single",
                                        color="primary",
                                        outline=True,
                                    )
                                ],
                                className="mb-3",
                            ),
                            html.Div(id="app15_single_result"),
                        ]
                    ),
                ),
                dbc.Tab(
                    label="Import JSON",
                    tab_id="app15_tab_import",
                    children=html.Div(
                        [
                            html.Br(),
                            dbc.Button(
                                "Télécharger le modèle JSON",
                                id="app15_btn_template",
                                color="secondary",
                                outline=True,
                            ),
                            dcc.Upload(
                                id="app15_upload",
                                children=html.Div(
                                    "Glisser-déposer ou cliquer pour choisir un fichier .json"
                                ),
                                style={
                                    "border": "2px dashed #aaa",
                                    "borderRadius": "8px",
                                    "padding": "20px",
                                    "textAlign": "center",
                                    "margin": "12px 0",
                                    "cursor": "pointer",
                                },
                            ),
                            html.Div(id="app15_upload_msg"),
                            dash_table.DataTable(  # type: ignore[attr-defined]
                                id="app15_preview",
                                page_size=8,
                                columns=[{"name": c, "id": c} for c in ("ligne",) + PREVIEW_KEYS],
                                style_cell={"textAlign": "left"},
                            ),
                            html.Br(),
                            _field(
                                "Promotion par défaut",
                                dcc.Dropdown(
                                    id="app15_promo_import",
                                    options=[],
                                    clearable=True,
                                    placeholder="Facultatif : remplace la promotion indiquée dans le fichier",
                                ),
                            ),
                            dbc.Switch(
                                id="app15_skip_existing",
                                label="Ignorer les étudiants déjà existants",
                                value=False,
                                className="mb-3",
                            ),
                            dbc.Button(
                                "Simuler (aucune écriture)",
                                id="app15_btn_check",
                                color="primary",
                                outline=True,
                                className="me-2",
                            ),
                            html.Div(
                                style={"display": "inline-block"},
                                children=dcc.ConfirmDialogProvider(
                                    id="app15_confirm_import",
                                    message="Créer en base les étudiants du fichier ? Tout est annulé si une ligne est en erreur.",
                                    children=dbc.Button(
                                        "Importer", id="app15_btn_import", color="primary"
                                    ),
                                ),
                            ),
                            html.Br(),
                            html.Br(),
                            html.Div(id="app15_import_result"),
                        ]
                    ),
                ),
            ],
            active_tab="app15_tab_single",
        ),
    ]
)
