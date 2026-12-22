from dash import html, Output
import dash_bootstrap_components as dbc
from . import data as absences_tools
from identity import SESSION_READY_INPUT, current_identity


teacher_layout = html.Div(
    [
        html.Div(
            [html.Label("Absences à mes séances :"), html.Div(id="seance_enseignant")],
            className="dropdown-container",
        ),  # Conteneur avec une classe pour l'ajouter au style CSS
        html.Div(
            [html.Label("Absences dans mes modules :"), html.Div(id="module_enseignant")],
            className="dropdown-container",
        ),  # Conteneur avec une classe pour l'ajouter au style CSS
    ]
)


def register_callbacks(app):
    @app.callback(
        Output("seance_enseignant", "children"),
        SESSION_READY_INPUT,
    )
    def update_table_abs_seance(
        _session_ready,
    ):
        # df_abs = absences_tools.get_absenceByResponsableId(user_id)
        token, user_id, _ = current_identity()
        df_abs = absences_tools.get_absences(token, id_responsable=user_id)
        table_absence = dbc.Table.from_dataframe(
            df_abs,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_absence]

    @app.callback(
        Output("module_enseignant", "children"),
        SESSION_READY_INPUT,
    )
    def update_table_abs_module(
        _session_ready,
    ):
        # df_abs = absences_tools.get_absenceByEnseignantId(user_id)
        token, user_id, _ = current_identity()
        df_abs = absences_tools.get_absences(token, id_enseignant=user_id)
        table_absence = dbc.Table.from_dataframe(
            df_abs,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_absence]
