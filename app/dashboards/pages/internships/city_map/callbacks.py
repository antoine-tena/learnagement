from dash import html
from dash.dependencies import Input, Output
from requests import RequestException

import app_tools
from identity import SESSION_READY_INPUT, current_token

from .. import data as stages_tools
from .summary import city_markers, cohort_labels, group_by_city, map_summary


def register_callbacks(app):
    @app.callback(
        Output("stage_map_cohort", "options"),
        Output("stage_map_summary", "children"),
        Output("stage_map_markers", "children"),
        SESSION_READY_INPUT,
        Input("stage_map_cohort", "value"),
    )
    def show_internship_map(_session_ready, cohort):
        try:
            locations = stages_tools.get_internship_locations(current_token())
        except RequestException as exc:
            message = app_tools.api_error_message(exc)
            return [], html.Div(message, className="alert alert-danger"), []
        options = sorted(set(cohort_labels(locations)))
        cities = group_by_city(locations, cohort)
        return options, map_summary(cities), city_markers(cities)
