from dash import dcc, html
from dash.dependencies import Input, Output
import pandas as pd
import plotly.graph_objs as go
from requests import RequestException

import app_tools
from . import data as notes_tools
from . import coefficients, selection
from identity import SESSION_READY_INPUT, current_identity

GRADE_COLUMNS = {
    "promo",
    "nom",
    "date",
    "id_etudiant",
    "etudiant",
    "evaluation",
    "assessment_status",
}

teacher_layout = html.Div(
    [
        html.H1(
            f"Visualisation des notes - prof ", style={"textAlign": "center", "marginBottom": "5px"}
        ),
        html.Div(
            children=[
                # choix de la promo
                dcc.Dropdown(
                    id="choix_promo_prof",
                    options=[],  # [{'label': 'Toutes les promos', 'value': 'all'}],
                    # +[{'label': promo['id_promo'], 'value': ', '.join(map(str, promo['etudiants']))} for promo in promo_disponibles],
                    # value=', '.join(map(str, promo_disponibles[0]['etudiants'])),
                    value="all",
                    style={"width": "48%"},
                ),
                # choix de la matière
                dcc.Dropdown(id="choix_matiere_prof", options=[], style={"width": "48%"}),
                # choix du contrôle
                dcc.Dropdown(id="choix_controle_prof", style={"width": "48%", "margin": "auto"}),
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
            id="affichage_note_prof",
            config={"displayModeBar": False},
            style={"margin": "10px auto", "marginTop": "5px", "marginBottom": "0px"},
        ),
        # affichage du classement
        html.Div(
            id="affichage_classement_prof",
            style={
                "textAlign": "center",
                "fontSize": 18,
                "marginTop": "0px",
                "whiteSpace": "pre-wrap",
            },
        ),
        coefficients.coefficients_layout,
    ]
)


def register_callbacks(app):
    coefficients.register_callbacks(app)

    # mise à jour des promo
    @app.callback(
        Output("choix_promo_prof", "options"),
        SESSION_READY_INPUT,
    )
    def update_options_promo_prof(_session_ready):
        token, prof_id, _ = current_identity()
        if not prof_id or not token:
            return []
        try:
            df = notes_tools.get_data_prof(token, prof_id)
        except RequestException:
            return []
        if df is None or not isinstance(df, pd.DataFrame) or df.empty or "promo" not in df.columns:
            return []
        promo = df["promo"].drop_duplicates()
        return [{"label": p, "value": p} for p in promo]

    # Callback pour choisir la matiere
    @app.callback(
        Output("choix_matiere_prof", "value"),
        Output("choix_matiere_prof", "options"),
        Input("choix_promo_prof", "value"),
        prevent_initial_call=True,
    )
    def update_matiere(promo_selectionnee):
        token, prof_id, _ = current_identity()
        if not promo_selectionnee or promo_selectionnee == "all":
            return None, []
        try:
            prof_data = notes_tools.get_data_prof(token, prof_id)
        except RequestException:
            return None, []
        if (
            prof_data is None
            or not isinstance(prof_data, pd.DataFrame)
            or prof_data.empty
            or not {"promo", "nom"}.issubset(prof_data.columns)
        ):
            return None, []

        modules = prof_data[prof_data["promo"] == promo_selectionnee]["nom"].drop_duplicates()
        options_controles = [{"label": m, "value": m} for m in modules]
        matiere_selectionnee = options_controles[0]["value"] if options_controles else None
        return matiere_selectionnee, options_controles

    # Callback choix de controle en fonction de la matière sélectionnée
    @app.callback(
        Output("choix_controle_prof", "options"),
        Output("choix_controle_prof", "value"),
        Input("choix_matiere_prof", "value"),
        Input("choix_promo_prof", "value"),
        prevent_initial_call=True,
    )
    def update_controles(matiere_selectionnee, promo_selectionnee):
        token, prof_id, _ = current_identity()
        options_controles = [{"label": "Moyenne", "value": "moyenne"}]
        if not matiere_selectionnee or not promo_selectionnee:
            return options_controles, "moyenne"
        try:
            prof_data = notes_tools.get_data_prof(token, prof_id)
        except RequestException:
            return options_controles, "moyenne"
        if (
            prof_data is None
            or not isinstance(prof_data, pd.DataFrame)
            or prof_data.empty
            or not {"promo", "nom", "date"}.issubset(prof_data.columns)
        ):
            return options_controles, "moyenne"

        dates = prof_data[
            (prof_data["promo"] == promo_selectionnee) & (prof_data["nom"] == matiere_selectionnee)
        ]["date"].drop_duplicates()
        options_controles.extend(
            {"label": "Eval. du " + str(date), "value": str(date)} for date in dates
        )
        return options_controles, "moyenne"

    # Callback en fonction du controle sélectionné
    @app.callback(
        Output("affichage_note_prof", "figure"),
        Output("affichage_classement_prof", "children"),
        Input("choix_promo_prof", "value"),
        Input("choix_matiere_prof", "value"),
        Input("choix_controle_prof", "value"),
        prevent_initial_call=True,
    )
    def update_graphique(promo_selectionnee, matiere_selectionnee, controle_selectionne):
        token, prof_id, _ = current_identity()
        if not promo_selectionnee or not matiere_selectionnee:
            return go.Figure().update_layout(title="Aucune donnée"), "Aucune donnée"
        try:
            prof_data = notes_tools.get_data_prof(token, prof_id)
        except RequestException as exc:
            msg = app_tools.api_error_message(exc)
            return go.Figure().update_layout(title=msg), msg

        if (
            prof_data is None
            or not isinstance(prof_data, pd.DataFrame)
            or prof_data.empty
            or not GRADE_COLUMNS.issubset(prof_data.columns)
        ):
            return go.Figure().update_layout(title="Aucune donnée"), "Aucune donnée"

        try:
            if controle_selectionne == "moyenne":
                selected = selection.teacher_average(
                    token, prof_id, promo_selectionnee, matiere_selectionnee
                )
            else:
                in_module = (prof_data["promo"] == promo_selectionnee) & (
                    prof_data["nom"] == matiere_selectionnee
                )
                selected = selection.teacher_assessment(prof_data[in_module], controle_selectionne)
        except RequestException as exc:
            msg = app_tools.api_error_message(exc)
            return go.Figure().update_layout(title=msg), msg
        notes_promo = selected.promo_grades

        if notes_promo.empty:
            message = selected.notice or "Aucune donnée"
            return go.Figure().update_layout(title="Aucune donnée"), message

        _, moyenne, mediane, ecart_type, X_notes, Y_notes, _ = notes_tools.calcul_informations(
            notes_promo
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
                marker_color="#007bff",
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
        classement_text = "\n".join(
            [
                f"Moyenne : {moyenne:.2f}/20 , Médiane : {mediane:.2f}/20 , Ecart-type : {ecart_type:.2f},",
                "Podium :",
                *selected.podium,
                *([selected.notice] if selected.notice else []),
            ]
        )

        return fig, classement_text


# if __name__=='__main__':
#     app.run_server(debug=True)
