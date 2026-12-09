"""Rendu de la barre latérale de navigation Dash."""

import os

import dash_bootstrap_components as dbc
from dash import get_relative_path, html

from core.logging import logger
from core.urls import web_url

from .registry import icon_map

LOGO = "https://placehold.co/100x100"


def render_sidebar(section, status, menu_items):
    logger.debug("menu %s : %s", section, menu_items[section])
    links = []
    # Logo + titre
    links.append(
        html.Div(
            [html.Img(src=LOGO, style={"width": "3rem"}), html.H2(section.capitalize())],
            className="sidebar-header",
        )
    )
    links.append(html.Hr())
    # Navigation
    navs = []
    for label, key in menu_items[section]:
        href = get_relative_path(f"/{section}/{key}")
        icon_class = icon_map.get(key, "fa-solid fa-circle")  # icône par défaut si manquante
        navs.append(
            dbc.NavLink(
                [html.I(className=icon_class, style={"marginRight": "2rem"}), label],
                href=href,
                id=f"link-{key}",
                className="menu-item",
            )
        )
    navs.append(html.Hr())
    icon_class = icon_map.get("dashboard", "fa-solid fa-circle")
    navs.append(
        dbc.NavLink(
            [html.I(className=icon_class, style={"marginRight": "2rem"}), "PHP Dashboard"],
            href=web_url(),
            id="link-php-dashboard",
            className="menu-item",
        )
    )
    env = os.getenv("ENV")
    if env == "dev":
        next_url = "{}://{}:{}".format(
            os.getenv("INSTANCE_PROTOCOL"),
            os.getenv("INSTANCE_HOST"),
            os.getenv("FRONT_NEXTAUTH_PORT"),
        )
        navs.append(
            dbc.NavLink(
                [html.I(className=icon_class, style={"marginRight": "2rem"}), "NextJS Dashboard"],
                href=next_url,
                id="link-php-dashboard",
                className="menu-item",
            )
        )
    icon_class = icon_map.get("exit", "fa-solid fa-circle")
    navs.append(
        dbc.NavLink(
            [html.I(className=icon_class, style={"marginRight": "2rem"}), "Déconnexion"],
            href=web_url("/logout"),
            id="link-php-dashboard",
            className="menu-item",
        )
    )

    links.append(dbc.Nav(navs, vertical=True, pills=True))

    return html.Div(
        links,
        className="sidebar",
        style={"overflowY": "auto", "maxHeight": "100vh", "paddingBottom": "50px"},
    )
