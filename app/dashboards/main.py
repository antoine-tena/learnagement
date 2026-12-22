import os

import dash_bootstrap_components as dbc
from core.logging import logger
from core.monitoring import init_monitoring
from core.urls import base_path, web_url
from auth import SECRET_KEY, SESSION_READY_ID, FlaskAuth, token_from_cookie
from dash import Input, Output, dcc, html
from dotenv import load_dotenv
from flask import jsonify
from identity import current_identity
from main_app import (
    LOGO,
    build_menu_items,
    icon_map,
    import_apps,
    render_legal_links,
    render_sidebar as _render_sidebar,
    run_server,
)


load_dotenv()
init_monitoring()


# Utilisation
app = FlaskAuth(
    __name__,
    url_base_pathname=base_path(),
    suppress_callback_exceptions=True,
    external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.FONT_AWESOME],
)

server = app.server
server.secret_key = SECRET_KEY
time_out = int(os.getenv("SESSION_TIMEOUT"))

registered_callbacks = set()

apps = import_apps()

environment = os.getenv("ENV")  # prod or dev
menu_items = build_menu_items(environment)


def render_sidebar(section):
    return _render_sidebar(section, menu_items)


app.layout = html.Div(
    [
        dcc.Location(id="url", refresh=False),
        dcc.Store(id=SESSION_READY_ID, storage_type="memory", data=False),
        # Toujours dans le DOM : son callback se déclenche dès la session ouverte
        dcc.Store(id="apc-ens-raw-store"),
        dcc.Location(id="url-redirect", refresh=True),
        html.Div(id="sidebar"),
        html.Div(id="page-content", className="content"),
        render_legal_links(),
    ]
)


# Callback pour mettre à jour la sidebar
@app.callback(
    Output("sidebar", "children"),
    Input("url", "href"),
    Input("url", "pathname"),
    Input(SESSION_READY_ID, "data"),
)
def update_sidebar(url, pathname, _is_session_ready):
    logger.info("update_sidebar")
    section = page_parts(pathname)[0]
    if section in menu_items:
        return render_sidebar(section)
    else:
        # Chemin non reconnu : sidebar vide ou message par défaut
        return html.Div(
            [html.H2("Bienvenue"), html.P("Veuillez sélectionner une section valide dans l'URL.")],
            className="p-3",
        )


# Callback pour rendre le bon contenu
@app.callback(
    Output("page-content", "children"),
    Output(SESSION_READY_ID, "data"),
    Input("url", "href"),
    Input("url", "pathname"),
)
def render_page(url, pathname):
    """La page demandée, et vrai si la session est ouverte. Le jeton reste au serveur."""
    try:
        if not token_from_cookie():
            logger.info("no token")
            return sign_in_again("No Token, session closed, connection required."), False
        identity = current_identity()
        logger.info("user %s connected", identity.user_id)
        return render_page_content(url, pathname, identity.token, identity.role), True
    except Exception as e:
        logger.exception(e)
        return sign_in_again("Session closed, connection required."), False


def sign_in_again(message):
    """Le lien qui ferme la session du web, d'où l'on se reconnecte."""
    return html.Div([html.A(href=web_url("/logout"), target="_top", children=message)])


def render_page_content(url, pathname, token, role):
    """La page de l'URL, si elle est au menu du rôle de l'utilisateur ; sinon 403 ou 404.

    L'URL ne suffit pas : un étudiant qui tape `/administratif/…` n'en voit pas la page.
    """
    logger.info("render_page_content")

    parts = page_parts(pathname)  # ['enseignant', 'app2'] ou ['enseignant']
    section, key = parts[0], parts[1] if len(parts) > 1 else None
    if section not in menu_items or (key is not None and key not in apps):
        return error_page("404: Not found", f"La page {pathname} n'existe pas.")
    if section != role or (key is not None and key not in role_page_keys(role)):
        return error_page("403: Forbidden", "Cette page n'est pas ouverte à votre profil.")
    if key is None:
        return html.Div(
            [
                html.H2(f"Section: {section.capitalize()}"),
                html.P("Sélectionnez une rubrique dans la barre latérale."),
            ],
            className="p-3",
        )
    layout, register_cb = apps[key]
    if register_cb and key not in registered_callbacks:
        register_cb(app)
        registered_callbacks.add(key)
    return layout() if callable(layout) else layout


def page_parts(pathname: str | None) -> list[str]:
    """Les morceaux du chemin de la page, sans le préfixe sous lequel Dash est servi."""
    if not pathname:
        return [""]
    return (app.strip_relative_path(pathname) or "").split("/")


def role_page_keys(role: str) -> set[str]:
    """Les pages au menu d'un rôle, les seules qu'il peut ouvrir."""
    return {key for _label, key in menu_items.get(role, [])}


def error_page(title: str, message: str) -> html.Div:
    return html.Div(
        [html.H1(title, className="text-danger"), html.Hr(), html.P(message)],
        className="p-3 bg-light rounded-3",
    )


for key, (_, register_cb) in apps.items():
    if register_cb and key not in registered_callbacks:
        register_cb(app)
        registered_callbacks.add(key)


@server.route("/health")
def health():
    return jsonify(status="ok"), 200


if __name__ == "__main__":
    run_server(app, server)
