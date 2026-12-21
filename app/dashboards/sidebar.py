"""Menus et barre latérale de navigation."""
import os

import dash_bootstrap_components as dbc
from dash import html

from core.logging import logger


icon_map = {
    'app2': 'fa-solid fa-chart-pie',
    'app3': 'fa-solid fa-user-minus',
    'app4': 'fa-solid fa-user-graduate',
    'app5': 'fa-solid fa-chalkboard-teacher',
    'app7': 'fa-solid fa-briefcase',
    'app8': 'fa-solid fa-book',
    'app9': 'fa-solid fa-tasks',
    'app10': 'fa-solid fa-percentage',
    'apc_ens_dashboard': 'fa-solid fa-graduation-cap',
    'connected': 'fa-solid fa-check',
    'disconnected': 'fa-solid fa-xmark',
    'apc20_hub': 'fa-solid fa-graduation-cap',
    'dashboard': 'fa-solid fa-terminal',
    'exit': 'fa-solid fa-arrow-right-from-bracket',
}

LOGO = "https://placehold.co/100x100"

environment =  SECRET_KEY = os.getenv("ENV") # prod or dev
# Prod config
# Default sidebar menu
menu_items = {
    'administratif': [
        ('Absences', 'app3_administratif'),
        ('Gestion des stages', 'app10_administratif'),
        ('MCCC', 'app13_administratif'),
        ('Check', 'app14_administratif'),
        ('Charge enseignant', 'app7_administratif'),
        ('Approche par compétences', 'apc20_hub'),
        ('Gestion des étudiants', 'app15_administratif'),
        ('Maquette vs fichier', 'app16_administratif'),
    ],
    'enseignant': [
        ('Vue modules', 'app5_enseignant_view'),
        ('MaJ modules', 'app5_enseignant_edit'),
        ('Dépendance Séances', 'app11'),
        ('MaJ Dépendance Séances', 'app11_new'),
        ('Absences', 'app3_enseignant'),
        ('Notes', 'app4_enseignant'),
        ('Charge de travail', 'app7_enseignant'),
        ('Tutorat stages', 'app10_enseignant'),
        ('Maquette vs fichier', 'app16_administratif'),  # responsables de filière (filtré par le backend)
        ('Approche par compétences', 'apc20_hub'),
      
    ],
    'etudiant': [
        ('Stages', 'app10_etudiant'),
    ]
}

if environment == "dev":
    menu_items['etudiant'] += [
        ('Compétences', 'app2'),
        ('Absences', 'app3_etudiant'),
        ('Notes', 'app4_etudiant'),
        ('Dépendance Séances', 'app11'),
        ('Charge de travail', 'app7_etudiant'),
        ('Avancement rendus', 'app9'),
        ('Approche par compétences', 'apc20_hub'),
    ]

#SECRET_KEY = os.getenv("INSTANCE_SECRET").encode()


def render_sidebar(section, status):
    # AJOUTE CES DEUX LIGNES POUR LE DÉBOGAGE :
    logger.info(f"====== CRÉATION DU MENU POUR : {section} ======")
    logger.info(f"====== CONTENU DU MENU : {menu_items[section]} ======")
    links = []
    # Logo + titre
    links.append(html.Div([
        html.Img(src=LOGO, style={ 'width': '3rem' }),
        html.H2(section.capitalize())
    ], className='sidebar-header'))
    links.append(html.Hr())
    # Navigation
    navs = []
    for label, key in menu_items[section]:
        href = f"/{section}/{key}"
        icon_class = icon_map.get(key, 'fa-solid fa-circle')  # icône par défaut si manquante
        navs.append(
            dbc.NavLink([
                html.I(className=icon_class, style={'marginRight': '2rem'}),
                label
            ], href=href, id=f"link-{key}", className='menu-item')
        )
    navs.append(html.Hr())
    instance_url = os.getenv("INSTANCE_URL")
    front_php_url = os.getenv("FRONT_PHP_URL")
    front_nextauth_url = os.getenv("FRONT_NEXTAUTH_URL_URL")

    icon_class = icon_map.get("dashboard", 'fa-solid fa-circle')
    navs.append(
        dbc.NavLink([
            html.I(className=icon_class, style={'marginRight': '2rem'}),
            "PHP Dashboard"
        ], href=f"{front_php_url}", id=f"link-php-dashboard", className='menu-item')
    )
    env = os.getenv("ENV")
    if env == "dev":
        next_auth_port = os.getenv("FRONT_NEXTAUTH_PORT")
        navs.append(
            dbc.NavLink([
                html.I(className=icon_class, style={'marginRight': '2rem'}),
                "NextJS Dashboard"
            ], href=f"{front_nextauth_url}", id=f"link-php-dashboard", className='menu-item')
        )
    icon_class = icon_map.get("exit", 'fa-solid fa-circle')
    navs.append(
        dbc.NavLink([
            html.I(className=icon_class, style={'marginRight': '2rem'}),
            "Déconnexion"
        ], href=f"{instance_url}/logout", id=f"link-php-dashboard", className='menu-item')
    )

    links.append(dbc.Nav(navs, vertical=True, pills=True))

    return html.Div(links, className='sidebar',style={'overflowY': 'auto', 'maxHeight': '100vh', 'paddingBottom': '50px'})
