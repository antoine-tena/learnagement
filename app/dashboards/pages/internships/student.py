from dash import html, dcc
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
from . import data as stages_tools
from identity import SESSION_READY_INPUT, current_identity


# Définition de la mise en page de l'application
student_layout = html.Div(
    children=[
        html.H1(children="Représentation des Stages"),
        html.Div(
            style={
                "display": "inline-block",
                "verticalAlign": "top",
            },
            children=[
                html.H2(children="Stages"),
                dcc.Input(id="fake", value="0", type="hidden"),
                html.Div(id="table_stages_etudiant"),
            ],
        ),
    ]
)


def register_callbacks(app):
    @app.callback(
        Output(component_id="table_stages_etudiant", component_property="children"),
        Input(component_id="fake", component_property="value"),
        SESSION_READY_INPUT,
    )
    def display_table(user_id_fake, _session_ready):
        token, user_id, _ = current_identity()
        df_stages = stages_tools.get_stages_by_studentId(token, user_id)
        table_stages = dbc.Table.from_dataframe(
            df_stages,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_stages]
