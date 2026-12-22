from dash import dcc, html
from dash.dependencies import Input, Output
import pandas as pd
import plotly.graph_objs as go
from requests import RequestException

import app_tools
from . import data as notes_tools
from . import selection, student_averages
from .status import GRADED_STATUS, status_label
from identity import SESSION_READY_INPUT, current_identity

student_layout = html.Div(
    [
        html.H1(f"Visualisation des notes", style={"textAlign": "center", "marginBottom": "5px"}),
        html.Div(
            children=[
                # choix de la matière
                dcc.Dropdown(id="choix_matiere_eleve", options=[], style={"width": "48%"}),
                # choix du contrôle
                dcc.Dropdown(
                    id="choix_controle_eleve",
                    style={"width": "48%", "margin": "auto"},
                    options=[{"label": "Moyenne", "value": "moyenne"}],
                    value="moyenne",
                ),
            ],
            style={
                "display": "flex",
                "justifyContent": "center",
                "alignItems": "center",
                "gap": "10px",
                "marginBottom": "3px",
            },
        ),
        # affichage des notes
        dcc.Graph(
            id="affichage_note_eleve",
            config={"displayModeBar": False},
            style={"margin": "10px auto", "marginTop": "5px", "marginBottom": "3px"},
        ),
        # affichage du classement
        html.Div(
            id="affichage_classement_eleve",
            style={"textAlign": "center", "fontSize": 18, "marginTop": 5},
        ),
        student_averages.averages_layout,
    ]
)


def _assessment_label(row) -> str:
    status = row.get("assessment_status", GRADED_STATUS)
    suffix = "" if status == GRADED_STATUS else f" ({status_label(status)})"
    return f"Eval. du {row['date']}{suffix}"


def register_callbacks(app):
    student_averages.register_callbacks(app)

    @app.callback(
        Output("choix_matiere_eleve", "options"),
        SESSION_READY_INPUT,
    )
    def update_choix_matiere_eleve(_session_ready):
        token, id_etudiant, _ = current_identity()
        if not id_etudiant or not token:
            return []
        try:
            modules = notes_tools.get_modules_byIdEtudiant(token, id_etudiant)
        except RequestException:
            return []
        if (
            modules is None
            or not isinstance(modules, pd.DataFrame)
            or modules.empty
            or not {"code_module", "nom", "id_module"}.issubset(modules.columns)
        ):
            return []
        return [
            {"label": f"{row['code_module']} {row['nom']}", "value": row["id_module"]}
            for _, row in modules.iterrows()
        ]

    # Callback en fonction de la matière sélectionnée
    @app.callback(
        Output("choix_controle_eleve", "options"),
        # Output('choix_controle_eleve', 'value'),
        Input("choix_matiere_eleve", "value"),
        SESSION_READY_INPUT,
    )
    def update_controles(matiere_selectionnee, _session_ready):
        token, user_id, _ = current_identity()
        options_controles = [{"label": "Moyenne", "value": "moyenne"}]
        if not matiere_selectionnee or not user_id or not token:
            return options_controles
        try:
            data_matiere = notes_tools.get_notes_eleves(token, user_id)
        except RequestException:
            return options_controles
        if (
            data_matiere is None
            or not isinstance(data_matiere, pd.DataFrame)
            or data_matiere.empty
            or not {"id_module", "date"}.issubset(data_matiere.columns)
        ):
            return options_controles

        data_matiere = data_matiere[data_matiere["id_module"] == matiere_selectionnee]
        options_controles.extend(
            {"label": _assessment_label(row), "value": str(row["date"])}
            for _, row in data_matiere.iterrows()
        )
        return options_controles

    # Callback en fonction du controle sélectionné
    @app.callback(
        Output("affichage_note_eleve", "figure"),
        Output("affichage_classement_eleve", "children"),
        Input("choix_matiere_eleve", "value"),
        Input("choix_controle_eleve", "value"),
        SESSION_READY_INPUT,
    )
    def update_graphique(matiere_selectionnee, controle_selectionne, _session_ready):
        token, user_id, _ = current_identity()
        if not matiere_selectionnee:
            return go.Figure().update_layout(title="Aucune donnée"), "Aucune donnée"

        try:
            data_matiere = notes_tools.get_notes_eleves(token, user_id)
        except RequestException as exc:
            msg = app_tools.api_error_message(exc)
            return go.Figure().update_layout(title=msg), msg

        if (
            data_matiere is None
            or not isinstance(data_matiere, pd.DataFrame)
            or data_matiere.empty
            or not {"id_module", "assessment_status"}.issubset(data_matiere.columns)
        ):
            return go.Figure().update_layout(title="Aucune donnée"), "Aucune donnée"

        notes_eleve = data_matiere[data_matiere["id_module"] == matiere_selectionnee]
        if notes_eleve.empty:
            return go.Figure().update_layout(title="Aucune donnée"), "Aucune donnée"

        try:
            if controle_selectionne == "moyenne":
                selected = selection.student_average(
                    token, user_id, matiere_selectionnee, notes_eleve
                )
            elif controle_selectionne:
                selected = selection.student_assessment(
                    token, matiere_selectionnee, controle_selectionne, notes_eleve
                )
            else:
                return go.Figure().update_layout(title="Aucune donnée"), "Aucune donnée"
        except RequestException as exc:
            msg = app_tools.api_error_message(exc)
            return go.Figure().update_layout(title=msg), msg
        notes_promo, note_eleve = selected.promo_grades, selected.own_grade
        if note_eleve is None or notes_promo.empty:
            message = selected.notice or "Aucune donnée"
            return go.Figure().update_layout(title=message), message

        # Calcul des informations
        classement, moyenne, mediane, ecart_type, X_notes, Y_notes, couleur = (
            notes_tools.calcul_informations(notes_promo, note_eleve)
        )

        fig = go.Figure()

        # ajout de la moyenne
        fig.add_vline(
            x=moyenne,
            line=dict(color="#FF0500", dash="dash"),
            annotation_text=f"Moyenne : {moyenne:.2f}",
            annotation_position="top right",
        )

        # ajout de la médiane
        fig.add_vline(
            x=mediane,
            line=dict(color="#FF8400", dash="dash"),
            annotation_text=f"Médiane : {mediane:.2f}",
            annotation_position="top right",
            annotation_y=0.95,  # décaller l'affichage pour que la médiane soit en dessous de la moyenne
        )

        # barres des notes des étudiants
        fig.add_trace(
            go.Bar(
                x=X_notes,
                y=Y_notes,
                offset=0,  # la barre couvre sa tranche, de n à n + 1
                marker_color=couleur,
                text=[str(y) if y > 0 else "" for y in Y_notes],
                textposition="inside",
                name="Nombre d'étudiants",
            )
        )

        max_y = max(Y_notes) + 1  # on ajoute un espace
        fig.update_layout(
            title=f"Distribution des notes de la promo :",
            title_font=dict(size=15),
            xaxis=dict(title="Notes", tickmode="linear", tick0=0, dtick=1),
            yaxis=dict(title="Nombre d'étudiants", range=[0, max_y]),
            showlegend=False,
            plot_bgcolor="rgba(240,240,240,1)",
        )

        # affichage du classement :
        suffixe = "er" if classement == 1 else "e"
        classement_text = (
            f"Note : {note_eleve:.2f}/20 - Classement : {classement}{suffixe}/{len(notes_promo)} {selected.notice}",
        )

        return fig, classement_text
