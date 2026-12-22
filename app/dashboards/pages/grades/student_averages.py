"""Les moyennes de l'étudiant par module et par UE, chacune dite pondérée ou non."""

from dash import html
from dash.dependencies import Output
from requests import RequestException

import app_tools
from identity import SESSION_READY_INPUT, current_identity
from . import data as notes_tools
from .status import weighting_label

averages_layout = html.Div(id="moyennes_eleve", style={"textAlign": "center"})


def _line(code: str, name: str, average: dict) -> html.Li:
    text = f"{code} {name} : {average['evaluation']:.2f}/20 ({weighting_label(average['is_weighted'])})"
    if average["is_weighted"] and average.get("has_unweighted_module"):
        text += ", dont un module à moyenne non pondérée"
    return html.Li(text)


def _section(title: str, lines: list) -> list:
    return [html.H3(title), html.Ul(lines, style={"listStyle": "none"})] if lines else []


def render_averages(averages: dict) -> list:
    modules = [
        _line(module["code_module"], module["nom"], module)
        for module in averages.get("modules", [])
    ]
    units = [
        _line(unit["learning_unit_code"], unit["learning_unit_name"], unit)
        for unit in averages.get("learning_units", [])
    ]
    return _section("Moyennes par module", modules) + _section("Moyennes par UE", units)


def register_callbacks(app):

    @app.callback(
        Output("moyennes_eleve", "children"),
        SESSION_READY_INPUT,
    )
    def update_moyennes_eleve(_session_ready):
        token, id_etudiant, _ = current_identity()
        if not id_etudiant or not token:
            return []
        try:
            averages = notes_tools.get_student_averages(token, id_etudiant)
        except RequestException as exc:
            return app_tools.api_error_message(exc)
        return render_averages(averages) if isinstance(averages, dict) else []
