

from dotenv import load_dotenv
import os

import dash_bootstrap_components as dbc
from flask import session, jsonify
from dash import Input, Output, dcc, html, State
from auth import FlaskAuth, decode_token, token_from_cookie

from core.logging import logger


load_dotenv()



# Utilisation
app = FlaskAuth(__name__, suppress_callback_exceptions=True, external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.FONT_AWESOME])

server = app.server
server.secret_key = os.getenv('JWT_SIGNING_KEY')
time_out = int(os.getenv('SESSION_TIMEOUT'))

registered_callbacks = set()

# Importer les layouts des différentes applications
def import_apps():
    from app2_spyder_plot_competences import app2_layout, register_callbacks as register_callbacks_app2
    from app3_absenteisme_administratif import app3_administratif_layout, register_callbacks as register_callbacks_app3_administratif
    from app3_absenteisme_enseignant import app3_enseignant_layout, register_callbacks as register_callbacks_app3_enseignant
    from app3_absenteisme_etudiant import app3_etudiant_layout, register_callbacks as register_callbacks_app3_etudiant
    from app4_notes_enseignant import app4_enseignant_layout, register_callbacks as register_callbacks_app4_enseignant
    from app4_notes_eleve import app4_etudiant_layout, register_callbacks as register_callbacks_app4_etudiant
    from app5_module_enseignant_view import app5_enseignant_view_layout, register_callbacks_view as register_callbacks_app5_enseignant_view
    from app5_module_enseignant_edit import app5_enseignant_edit_layout, register_callbacks_edit as register_callbacks_app5_enseignant_edit
    from app7_charge_administratif import app7_administratif_layout, register_callbacks as register_callbacks_app7_administratif
    from app7_charge_enseignant import app7_enseignant_layout, register_callbacks as register_callbacks_app7_enseignant
    from app7_charge_etudiant import app7_etudiant_layout, register_callbacks as register_callbacks_app7_etudiant
    from app9_rendus_etudiant import app9_layout, register_callbacks as register_callbacks_app9
    from app10_stage_administratif import app10_administratif_layout, register_callbacks as register_callbacks_app10_administratif
    from app10_stage_enseignant import app10_enseignant_layout, register_callbacks as register_callbacks_app10_enseignant
    from app10_stage_etudiant import app10_etudiant_layout, register_callbacks as register_callbacks_app10_etudiant
    from app11_dag_dependance import app11_layout, register_callbacks as register_callbacks_app11
    from app11_dag_dependance_new import app11_new_layout, register_callbacks as register_callbacks_app11_new
    from app13_mccc_administratif import app13_administratif_layout, register_callbacks as register_callbacks_app13_administratif
    from app14_check_administratif import app14_administratif_layout, register_callbacks as register_callbacks_app14_administratif    
    #from apc_dash.apc_hub import apc_hub_layout, register_apc_hub_callbacks
    from app15_etudiants_administratif import app15_administratif_layout, register_callbacks as register_callbacks_app15_administratif
    from app16_maquette_administratif import app16_administratif_layout, register_callbacks as register_callbacks_app16_administratif

    return {
        'app2': (app2_layout, register_callbacks_app2),
        'app3_administratif': (app3_administratif_layout, register_callbacks_app3_administratif),
        'app3_enseignant': (app3_enseignant_layout, register_callbacks_app3_enseignant),
        'app3_etudiant': (app3_etudiant_layout, register_callbacks_app3_etudiant),
        'app4_enseignant': (app4_enseignant_layout, register_callbacks_app4_enseignant),
        'app4_etudiant': (app4_etudiant_layout, register_callbacks_app4_etudiant),
        'app5_enseignant_view': (app5_enseignant_view_layout, register_callbacks_app5_enseignant_view),
        'app5_enseignant_edit': (app5_enseignant_edit_layout, register_callbacks_app5_enseignant_edit),
        'app7_administratif': (app7_administratif_layout, register_callbacks_app7_administratif),
        'app7_enseignant': (app7_enseignant_layout, register_callbacks_app7_enseignant),
        'app7_etudiant': (app7_etudiant_layout, register_callbacks_app7_etudiant),
        'app9': (app9_layout, register_callbacks_app9),
        'app10_administratif': (app10_administratif_layout, register_callbacks_app10_administratif),
        'app10_enseignant': (app10_enseignant_layout, register_callbacks_app10_enseignant),
        'app10_etudiant': (app10_etudiant_layout, register_callbacks_app10_etudiant),
        'app11': (app11_layout, register_callbacks_app11),
        'app11_new': (app11_new_layout, register_callbacks_app11_new),
        'app13_administratif': (app13_administratif_layout, register_callbacks_app13_administratif),
        'app14_administratif': (app14_administratif_layout, register_callbacks_app14_administratif),
        #'apc20_hub': (apc_hub_layout, register_apc_hub_callbacks),
        'app15_administratif': (app15_administratif_layout, register_callbacks_app15_administratif),
        'app16_administratif': (app16_administratif_layout, register_callbacks_app16_administratif),
    }

apps = import_apps()

# Après load_dotenv() : le menu dépend de ENV
from sidebar import menu_items, render_sidebar


app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    dcc.Store(id='token', storage_type="memory", data='none'),
    dcc.Store(id='user_id', storage_type="memory", data='0'),
    dcc.Store(id='role', storage_type="memory", data='none'),
    dcc.Store(id='status', storage_type="memory", data='not connected'), #deprecated
    # Stores des dashboards APC — toujours dans le DOM pour que leurs callbacks se déclenchent dès le token disponible
    dcc.Store(id='apc-ens-raw-store'),
    dcc.Location(id="url-redirect", refresh=True),
    html.Div(id='sidebar'),
    html.Div(id='page-content', className='content')
])


# Callback pour mettre à jour la sidebar
@app.callback(
    Output('sidebar', 'children'),
    Input('url', 'href'),
    Input('url', 'pathname'),
    Input('status', 'data')
)
def update_sidebar(url, pathname, status):
    logger.info("update_sidebar")
    if pathname and pathname.startswith('/enseignant'):
        return render_sidebar('enseignant', status)
    elif pathname and pathname.startswith('/etudiant'):
        return render_sidebar('etudiant', status)
    elif pathname and pathname.startswith('/administratif'):
        return render_sidebar('administratif', status)
    else:
        # Chemin non reconnu : sidebar vide ou message par défaut
        return html.Div([
            html.H2("Bienvenue"),
            html.P("Veuillez sélectionner une section valide dans l'URL.")
        ], className='p-3')



# Callback pour rendre le bon contenu
@app.callback(
    Output('page-content', 'children'),
    Output('token', 'data'),
    Output('user_id', 'data'), # ToDo must be moved to session
    Output('role', 'data'), # ToDo must be moved to session
    Output('status', 'data'), # ToDo must be moved to session
    Input('url', 'href'),
    Input('url', 'pathname'),
    State('token', 'data')
)

def render_page(url, pathname, token):
    try:
        jwt_token, user_id, main_role, status = check_auth_token()
        if status == "no token":
            instance_url = os.getenv("INSTANCE_URL")
            return html.Div([html.A(href=f"{instance_url}/logout", target="_top",
                    children="No Token, session closed, connection required.")]), jwt_token, user_id, main_role, status
        page_content = render_page_content(url, pathname, jwt_token)
        return page_content, jwt_token, user_id, main_role, status
    except Exception as e:
        logger.exception(e)
        instance_url = os.getenv("INSTANCE_URL")
        front_php_url = os.getenv("FRONT_PHP_URL")
        return html.Div(
            [html.A(href=f"{instance_url}/logout", target="_top",
                    children="Session closed, connection required.")]), "-1", "none", "none", "no token"


def check_auth_token():
    logger.info("check_auth_token")

    jwt_token = token_from_cookie()

    if not jwt_token:
        logger.info("no token")
        session.pop('token', None)
        return "-1", "none", "none", "no token"

    session['token'] = jwt_token
    #try:
    payload = decode_token(jwt_token)
    # Attach user info to the Flask global context
    if 'enseignant' in payload["roles"]:
        return jwt_token, payload['id'], "enseignant", "Connected"
    elif 'etudiant' in payload["roles"]:
        return jwt_token, payload['id'], "etudiant", "Connected"
    elif 'administratif' in payload["roles"]:
        return jwt_token, payload['id'], "administratif", "Connected"
    else:
        logger.error("Unknown user class")
        raise Exception("Unknown user class")


def render_page_content(url, pathname, token):


    parts = pathname.strip('/').split('/')  # ['enseignant', 'app2'] ou ['etudiant','app7'] ou ['enseignant'] etc.
    if len(parts) == 1:
        logger.info("render_page_content: No section selected")
        # page section landing
        return html.Div([
            html.H2(f"Section: {parts[0].capitalize()}"),
            html.P('Sélectionnez une rubrique dans la barre latérale.')
        ], className='p-3')
    section, key = parts[0], parts[1]
    if section in menu_items and key in apps:
        logger.info(f"render_page_content: {section} {key}")
        layout, register_cb = apps[key]
        if register_cb and key not in registered_callbacks:
            register_cb(app)
            registered_callbacks.add(key)

        return layout
    logger.info(f"render_page_content: 404 {pathname}")
    return html.Div([
        html.H1('404: Not found', className='text-danger'),
        html.Hr(),
        html.P(f"La page {pathname} n'existe pas." )
    ], className='p-3 bg-light rounded-3')

for key, (_, register_cb) in apps.items():
    if register_cb and key not in registered_callbacks:
        register_cb(app)
        registered_callbacks.add(key)

@server.route("/health")
def health():
    return jsonify(status="ok"), 200

if __name__ == '__main__':
    is_prod = os.getenv("ENV", "dev") == "prod"
    ssl_dir = os.getenv("DOCKER_SSL_EXTERNAL_DIR")

    if is_prod:  # Exécution en prod
        import gunicorn.app.base

        class StandaloneApp(gunicorn.app.base.BaseApplication):
            def __init__(self, app, options=None):
                self.options = options or {}
                self.application = app
                super().__init__()

            def load_config(self):
                for key, value in self.options.items():
                    self.cfg.set(key.lower(), value)

            def load(self):
                return self.application

        options = {
            "bind": "0.0.0.0:8050",
            "workers": 2,
            "certfile": os.path.join(ssl_dir, "cert.pem"),
            "keyfile": os.path.join(ssl_dir, "key.pem"),
            # Logs d'accès et d'erreurs vers stdout/stderr
            "accesslog": "-",        # Access log vers stdout
            # chemin sans argument d'URL : un jeton reçu en query string ne doit jamais être journalisé
            "access_log_format": '%(h)s "%(m)s %(U)s" %(s)s %(b)s "%(a)s"',
            "errorlog": "-",         # Error log vers stderr
            "loglevel": "info",      # Niveau de log
            # Optionnel : capturer les print() de votre app Flask
            "capture_output": True,
        }
        StandaloneApp(server, options).run()
    else: # Exécution en dev
        app.run(host='0.0.0.0', debug=True)
