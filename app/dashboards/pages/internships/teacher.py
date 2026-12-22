from dash import html, dcc, dash_table
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
from . import data as stages_tools
from identity import SESSION_READY_INPUT, current_identity

# Définition de la mise en page de l'application
teacher_layout = html.Div(
    children=[
        html.H1(children="Représentation des Stages"),
        html.Div(
            style={
                "display": "inline-block",
                "verticalAlign": "top",
            },
            children=[
                html.H2(children="Encadrement de stages"),
                dcc.Input(id="fake", value="0", type="hidden"),
                html.Div(id="table_stages"),
            ],
        ),
    ]
)


def register_callbacks(app):
    @app.callback(
        Output(component_id="table_stages", component_property="children"),
        Input(component_id="fake", component_property="value"),
        SESSION_READY_INPUT,
    )
    def display_table(user_id_fake, _session_ready):
        token, user_id, _ = current_identity()
        df = stages_tools.get_stages_by_supervisorId(token, user_id)
        table_stages = dash_table.DataTable(
            id="table_stage",
            data=df.to_dict("records"),
            style_cell_conditional=[
                {
                    "if": {
                        "column_id": "id_stage",
                    },
                    "display": "None",
                }
            ],
        )

        # table_stages = dbc.Table.from_dataframe(
        #     df,
        #     # Key styling options:
        #     striped=True,
        #     bordered=True,
        #     hover=True
        # )
        return [table_stages]
