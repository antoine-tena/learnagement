"""Les liens vers les pages légales du web, au bas de chaque écran des tableaux de bord."""

from dash import html

from core.urls import web_url

LEGAL_PAGES = (
    ("Mentions légales", "/mentions-legales"),
    ("Vos données", "/confidentialite"),
    ("Accessibilité : non conforme", "/accessibilite"),
)


def render_legal_links() -> html.Footer:
    links = [
        html.Li(html.A(label, href=web_url(path), target="_top"), className="list-inline-item")
        for label, path in LEGAL_PAGES
    ]
    return html.Footer(html.Ul(links, className="list-inline small"), className="content")
