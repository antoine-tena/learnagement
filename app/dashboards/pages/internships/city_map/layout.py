import dash_leaflet as dl
from dash import dcc, html

# Les tuiles sont chargées par le navigateur ; OpenStreetMap demande d'être cité.
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
TILE_ATTRIBUTION = (
    '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
)
FRANCE_CENTER = [46.6, 2.5]
DEFAULT_ZOOM = 6


def map_layout() -> html.Div:
    return html.Div(
        children=[
            html.H1("Carte des stages"),
            dcc.Dropdown(
                id="stage_map_cohort",
                options=[],
                placeholder="Toutes les promos",
                style={"maxWidth": "20rem"},
            ),
            html.Div(id="stage_map_summary", className="my-3"),
            dl.Map(
                [
                    dl.TileLayer(url=TILE_URL, attribution=TILE_ATTRIBUTION),
                    dl.LayerGroup(id="stage_map_markers"),
                ],
                center=FRANCE_CENTER,
                zoom=DEFAULT_ZOOM,
                style={"height": "65vh"},
            ),
        ]
    )
