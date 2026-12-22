from dash import html, Output
import dash_bootstrap_components as dbc
from . import data as absences_tools
from identity import SESSION_READY_INPUT, current_identity


student_layout = html.Div(
    [
        html.Div(
            [html.Label("Absences à mes séances :"), html.Div(id="seance_etudiant")],
            className="dropdown-container",
        ),  # Conteneur avec une classe pour l'ajouter au style CSS
    ]
)


def register_callbacks(app):
    @app.callback(
        Output("seance_etudiant", "children"),
        SESSION_READY_INPUT,
    )
    def update_table_abs_seance(
        _session_ready,
    ):
        # df_abs = absences_tools.get_absenceByEtudiantId(user_id)
        token, user_id, _ = current_identity()
        df_abs = absences_tools.get_absences(token, id_etudiant=user_id)
        table_absence = dbc.Table.from_dataframe(
            df_abs,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_absence]
