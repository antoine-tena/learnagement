"""Callbacks des tableaux de vérification."""
import logging
from dash import html
from dash.dependencies import Input, Output, State
import dash_bootstrap_components as dbc
import app14_check_tools
import pandas as pd


def register_tables(app):

    @app.callback(
        Output(component_id='table_sequencage_vs_maquette', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_sequencage_vs_maquette(token)
        table_sequencage_vs_maquette = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_sequencage_vs_maquette]

    @app.callback(
        Output(component_id='table_session_vs_maquette', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_session_vs_maquette(token)
        if df.empty:
            df = pd.DataFrame(columns=['truc', 'bidule'])
        table_session_vs_maquette = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_session_vs_maquette]


    @app.callback(
        Output(component_id='table_modules_sans_ue', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_module_without_learning_unit(token)
        table_modules_sans_ue = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_modules_sans_ue]


    @app.callback(
        Output(component_id='table_modules_sans_ac', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_module_without_apprentissage_critique(token)
        table_modules_sans_ac = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_modules_sans_ac]


    @app.callback(
        Output(component_id='div_enseignant_sans_cours', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_enseignant_sans_cours(token)
        table_enseignant_sans_cours = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_enseignant_sans_cours]


    @app.callback(
        Output(component_id='div_session_sans_enseignant', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_session_sans_enseignant(token)
        table_session_sans_enseignant = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_session_sans_enseignant]


    @app.callback(
        Output(component_id='div_modules_ects', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_module_ects(token)
        table_modules_ects = dbc.Table.from_dataframe(
            df,
            # Key styling options:
            striped=True,
            bordered=True,
            hover=True,
        )
        return [table_modules_ects]

    @app.callback(
        Output(component_id='div_session_corruption', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.check_session_corruption(token)
        if not df.empty:
            table_session_corruption = dbc.Table.from_dataframe(
                df,
                # Key styling options:
                striped=True,
                bordered=True,
                hover=True,
            )
            return [table_session_corruption]
        return [html.Label("No data available")]

    @app.callback(
        Output(component_id='div_auth', component_property='children'),
        Input(component_id='fake', component_property='value'),
        State(component_id='token', component_property='data')
    )
    def display_table(user_id_fake, token):
        df = app14_check_tools.get_access_auth(token)
        logging.info(df)
        if not df.empty:
            table_access_auth = dbc.Table.from_dataframe(
                df,
                # Key styling options:
                striped=True,
                bordered=True,
                hover=True,
            )
            logging.info(table_access_auth)
            return [table_access_auth]
        return [html.Label("No data available")]
