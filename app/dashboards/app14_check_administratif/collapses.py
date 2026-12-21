"""Callbacks des sections repliables."""
from dash.dependencies import Input, Output, State


def register_collapses(app):

    @app.callback(
        Output("collapse1", "is_open"),
        [Input("collapse-button1", "n_clicks")],
        [State("collapse1", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    # @app.callback(
    #     Output("collapse_session_vs_maquette", "is_open"),
    #     [Input("collapse_button_session_vs_maquette", "n_clicks")],
    #     [State("collapse_session_vs_maquette", "is_open")],
    # )
    # def toggle_collapse(n, is_open):
    #     if n:
    #         return not is_open
    #     return is_open

    @app.callback(
        Output("collapse2", "is_open"),
        [Input("collapse-button2", "n_clicks")],
        [State("collapse2", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse3", "is_open"),
        [Input("collapse-button3", "n_clicks")],
        [State("collapse3", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse4", "is_open"),
        [Input("collapse-button4", "n_clicks")],
        [State("collapse4", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse5", "is_open"),
        [Input("collapse-button5", "n_clicks")],
        [State("collapse5", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse6", "is_open"),
        [Input("collapse-button6", "n_clicks")],
        [State("collapse6", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse7", "is_open"),
        [Input("collapse-button7", "n_clicks")],
        [State("collapse7", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse8", "is_open"),
        [Input("collapse-button8", "n_clicks")],
        [State("collapse8", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open

    @app.callback(
        Output("collapse9", "is_open"),
        [Input("collapse-button9", "n_clicks")],
        [State("collapse9", "is_open")],
    )
    def toggle_collapse(n, is_open):
        if n:
            return not is_open
        return is_open
