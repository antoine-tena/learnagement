import os

import dash_bootstrap_components as dbc
from core.logging import logger
from core.monitoring import init_monitoring
from core.urls import base_path, web_url
from auth import SECRET_KEY, FlaskAuth, decode_token, token_from_cookie
from dash import Input, Output, State, dcc, html
from dotenv import load_dotenv
from flask import jsonify, session
from identity import SESSION_READY_ID
from main_app import (
    LOGO,
    build_menu_items,
    icon_map,
    import_apps,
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

NO_TOKEN_STATUS = "no token"

apps = import_apps()

environment = os.getenv("ENV")  # prod or dev
menu_items = build_menu_items(environment)


def render_sidebar(section, status):
    return _render_sidebar(section, status, menu_items)


app.layout = html.Div(
    [
        dcc.Location(id="url", refresh=False),
        dcc.Store(id=SESSION_READY_ID, storage_type="memory", data=False),
        dcc.Store(id="token", storage_type="memory", data="none"),
        dcc.Store(id="user_id", storage_type="memory", data="0"),
        dcc.Store(id="role", storage_type="memory", data="none"),
        dcc.Store(id="status", storage_type="memory", data="not connected"),  # deprecated
        # Stores des dashboards APC — toujours dans le DOM pour que leurs callbacks se déclenchent dès le token disponible
        dcc.Store(id="apc-ens-raw-store"),
        dcc.Location(id="url-redirect", refresh=True),
        html.Div(id="sidebar"),
        html.Div(id="page-content", className="content"),
    ]
)


# Callback pour mettre à jour la sidebar
@app.callback(
    Output("sidebar", "children"),
    Input("url", "href"),
    Input("url", "pathname"),
    Input("status", "data"),
)
def update_sidebar(url, pathname, status):
    logger.info("update_sidebar")
    section = page_parts(pathname)[0]
    if section in menu_items:
        return render_sidebar(section, status)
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
    Output("token", "data"),
    Output("user_id", "data"),  # ToDo must be moved to session
    Output("role", "data"),  # ToDo must be moved to session
    Output("status", "data"),  # ToDo must be moved to session
    Input("url", "href"),
    Input("url", "pathname"),
    State("token", "data"),
)
def render_page(url, pathname, token):
    try:
        jwt_token, user_id, main_role, status = check_auth_token(
            url
        )  # if token is none, check_auth_token will get it
        if status == NO_TOKEN_STATUS:
            page_content = sign_in_again("No Token, session closed, connection required.")
        else:
            page_content = render_page_content(url, pathname, jwt_token, main_role)
        is_ready = status != NO_TOKEN_STATUS
        return page_content, is_ready, jwt_token, user_id, main_role, status
    except Exception as e:
        logger.exception(e)
        return (
            sign_in_again("Session closed, connection required."),
            False,
            "-1",
            "none",
            "none",
            NO_TOKEN_STATUS,
        )


def sign_in_again(message):
    """Le lien qui ferme la session du web, d'où l'on se reconnecte."""
    return html.Div([html.A(href=web_url("/logout"), target="_top", children=message)])


def check_auth_token(url):
    logger.info("check_auth_token")

    jwt_token = token_from_cookie()

    session["token"] = jwt_token

    if not jwt_token:
        logger.info("no token")
        return "-1", "none", "none", NO_TOKEN_STATUS
    payload = decode_token(jwt_token)
    logger.info("user %s connected", payload["id"])
    if "enseignant" in payload["roles"]:
        return jwt_token, payload["id"], "enseignant", "Connected"
    elif "etudiant" in payload["roles"]:
        return jwt_token, payload["id"], "etudiant", "Connected"
    elif "administratif" in payload["roles"]:
        return jwt_token, payload["id"], "administratif", "Connected"
    else:
        logger.error("Unknown user class")
        raise Exception("Unknown user class")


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
