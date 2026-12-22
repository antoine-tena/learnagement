from dotenv import load_dotenv
import os
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import colorsys
import matplotlib.colors as mcolors  #
from dash import dcc, html
from dash.dependencies import Input, Output
import pandas as pd
from requests import RequestException

import app_tools
from core.logging import logger
from . import dependencies_data as dependances_tools
from . import modules_data as modules_tools
from identity import SESSION_READY_INPUT, current_identity, current_token

# DEPRECATED Must be updated

# variables de configuration
color_mode = "module"  # "groupe" ou "module"
edge_color = "#555"
node_radius = 0.05


def _has_columns(df, cols: set[str]) -> bool:
    return isinstance(df, pd.DataFrame) and not df.empty and cols.issubset(df.columns)


def compute_graph(token, id_module):
    df = dependances_tools.get_list_dependance_by_idModule(token, id_module)

    if _has_columns(df, {"id_sequence_prev", "id_sequence_next"}):
        # Créer le dag
        edges = [
            (row["id_sequence_prev"], row["id_sequence_next"])
            for _, row in df.iterrows()
            if row["id_sequence_next"] is not None
        ]

        df = dependances_tools.get_list_sequence_dependance_by_idModule(token, id_module)
        seq_cols = {"id_module_sequence", "type", "code_module", "nom", "commentaire"}
        if not _has_columns(df, seq_cols):
            return [], [], [], [], [], [], [], go.Scatter(), []

        nodes = [row["id_module_sequence"] for _, row in df.iterrows()]

        # node1, node2 = zip(*edges)

        # nodes = set(node1 + node2)

        G = nx.DiGraph()
        G.add_nodes_from(nodes)
        G.add_edges_from(edges)

        # Récupérer les informations des nœuds
        node_info = {
            row["id_module_sequence"]: {
                "type": row["type"],
                "code": row["code_module"],
                "nom_module": row["nom"],
                "nom_sequence": row["commentaire"],
            }
            for _, row in df.iterrows()
        }

        # Définir les couleurs des noeuds en fonction du mode de coloration chosii
        if color_mode == "groupe":
            # Coloration par groupe (composantes connexes)
            groups = list(nx.connected_components(G.to_undirected()))
            group_map = {node: i for i, group in enumerate(groups) for node in group}
            node_colors = [group_map[node] for node in nodes]
            color_palette = px.colors.qualitative.Set3
            color_map = {i: color_palette[i % len(color_palette)] for i in set(node_colors)}
            node_color_values = [color_map[group_map[node]] for node in nodes]

        elif color_mode == "module":
            # Coloration par code module
            unique_codes = {node_info[node]["code"] for node in nodes if node in node_info}
            code_map = {code: i for i, code in enumerate(unique_codes)}
            color_palette = px.colors.qualitative.Pastel
            color_map = {i: color_palette[i % len(color_palette)] for i in set(code_map.values())}
            node_color_values = [
                color_map[code_map[node_info[node]["code"]]] if node in node_info else "#CCCCCC"
                for node in nodes
            ]

        # Calcul des positions des nœuds avec un algo de disposition
        pos = nx.spring_layout(G)  # en vrai on peut le remplacer par d'autres algos

        edge_x = []
        edge_y = []
        arrows_x = []
        arrows_y = []
        annotations = []

        for edge in edges:
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])

            # Ajouter des coordonnées pour les flèches
            arrows_x.append((x0 + x1) / 2)
            arrows_y.append((y0 + y1) / 2)

            # Ajouter des annotations pour les flèches
            annotations.append(
                dict(
                    ax=x0,
                    ay=y0,
                    axref="x",
                    ayref="y",
                    x=x1,
                    y=y1,
                    xref="x",
                    yref="y",
                    showarrow=True,
                    arrowhead=1,
                    arrowsize=3,
                    arrowwidth=0.6,
                    arrowcolor=edge_color,
                )
            )

        # Tracés des arêtes
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y, line=dict(width=1, color=edge_color), hoverinfo="none"
        )

        # Tracés des nœuds avec les infos
        node_x = []
        node_y = []
        node_text = []
        node_hovertext = []
        for node in nodes:
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            if node in node_info:
                node_data = node_info[node]
                label = f"{node_data['type']}-{node_data['code']}"
                hover = f"{node_data['type']} - {node_data['code']}\n{node_data['nom_module']}\n{node_data['nom_sequence'] if node_data['nom_sequence'] else ''}"
            else:
                logger.warning("Le noeud %s n'a pas de données associées", node)
                label = "Unknown"
                hover = "No data"
            node_text.append(label)
            node_hovertext.append(hover)

        # Fonction pour assombrir une couleur (purement pour l'esthétique lol)
        def darken_color(color, factor=0.3):
            # Convertir la couleur d'un string ('rgb(255, 255, 255)') à un tuple (1.0, 1.0, 1.0)
            if color.startswith("rgb"):
                color = color.replace("rgb(", "").replace(")", "")
                rgb = tuple(int(c) / 255.0 for c in color.split(","))
            else:
                rgb = mcolors.to_rgb(color)
            hls = colorsys.rgb_to_hls(*rgb)  # Convertir RGB en HLS (Hue, Lightness, Saturation)
            darkened_hls = (
                hls[0],
                max(0, min(1, hls[1] * (1 - factor))),
                hls[2],
            )  # Assombrir la luminosité
            darkened_rgb = colorsys.hls_to_rgb(*darkened_hls)  # Et on repasse en RGB
            return mcolors.to_hex(darkened_rgb)

        # Assombrir les couleurs des contours des noeuds parce que c'est stylé
        dark_node_color_values = [darken_color(color) for color in node_color_values]

        return (
            node_x,
            node_y,
            node_text,
            node_color_values,
            node_hovertext,
            node_text,
            dark_node_color_values,
            edge_trace,
            annotations,
        )
    else:
        return [], [], [], [], [], [], [], go.Scatter(), []


dependencies_layout = html.Div(
    [
        html.H1("Dépendance des cours", style={"font-family": "verdana"}),
        dcc.Dropdown(
            id="app11_filtre_module",
            options=[],
            placeholder="Sélectionnez un module",
        ),
        dcc.Graph(id="dag", style={"marginTop": "30px", "height": 1000}),
    ]
)

######################################
# Call Backs
#


def register_callbacks(app):
    @app.callback(
        Output("app11_filtre_module", "options"),
        SESSION_READY_INPUT,
    )
    def update_filter_sequencage_option(_session_ready):
        token, user_id, role = current_identity()
        try:
            if role == "enseignant":
                df = modules_tools.get_moduleByEnseignantId(token, user_id)
            elif role == "etudiant":
                df = modules_tools.get_moduleByEtudiantId(token, user_id)
            else:
                return []
        except RequestException:
            return []

        if (
            df is None
            or not isinstance(df, pd.DataFrame)
            or df.empty
            or not {"id_module", "code_module"}.issubset(df.columns)
        ):
            return []

        options = [
            {"label": row["code_module"], "value": row["id_module"]}
            for _, row in df[["id_module", "code_module"]].drop_duplicates().iterrows()
        ]
        return options

    @app.callback(
        Output("dag", "figure"),
        Input("app11_filtre_module", "value"),
        prevent_initial_call=True,
    )
    def update_graph(id_module):
        token = current_token()
        if not id_module:
            return go.Figure().update_layout(title="Aucune donnée")

        try:
            (
                node_x,
                node_y,
                node_text,
                node_color_values,
                node_hovertext,
                node_text,
                dark_node_color_values,
                edge_trace,
                annotations,
            ) = compute_graph(token, id_module)
        except RequestException as exc:
            return go.Figure().update_layout(title=app_tools.api_error_message(exc))

        if not node_x:
            return go.Figure().update_layout(title="Aucune donnée")

        # tracer les noeuds avec les infos et les couleurs (contours assombris)
        node_trace = go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_text,
            textposition="top center",
            hovertext=node_hovertext,
            hoverinfo="text",
            marker=dict(
                size=10, color=node_color_values, line=dict(width=0.5, color=dark_node_color_values)
            ),
        )

        fig = go.Figure(
            data=[edge_trace, node_trace],
            layout=go.Layout(
                showlegend=False,
                hovermode="closest",
                margin=dict(b=0, l=0, r=0, t=0),
                xaxis=dict(showgrid=False, zeroline=False),
                yaxis=dict(showgrid=False, zeroline=False),
                annotations=annotations,
            ),
        )

        return fig
