from .. import data as stages_tools
import app_tools
import pandas as pd
import plotly.graph_objects as go
from dash import dash_table, dcc, html
from requests import RequestException


def _is_nonempty_df(df) -> bool:
    return isinstance(df, pd.DataFrame) and not df.empty


def get_entreprises(token):
    try:
        df_stages_with_supervisor = stages_tools.get_stages_with_supervisorId(token)
        df_stages_without_supervisor = stages_tools.get_stages_without_supervisorId(token)
    except RequestException:
        return []

    # liste des entreprises
    entreprises = []
    if _is_nonempty_df(df_stages_with_supervisor) and "entreprise" in df_stages_with_supervisor:
        entreprises = entreprises + df_stages_with_supervisor["entreprise"].tolist()
    if (
        _is_nonempty_df(df_stages_without_supervisor)
        and "entreprise" in df_stages_without_supervisor
    ):
        entreprises = entreprises + df_stages_without_supervisor["entreprise"].tolist()
    entreprises.sort()
    return entreprises


def get_teachers(token):
    try:
        dfi = app_tools.get_enseignants(token)
    except RequestException:
        return []
    if not _is_nonempty_df(dfi) or not {"ExplicitSecondaryK", "id_enseignant"}.issubset(
        dfi.columns
    ):
        return []
    intervenant_options = [
        {"label": row["ExplicitSecondaryK"], "value": row["id_enseignant"]}
        for _, row in dfi.iterrows()
    ]
    return intervenant_options


def get_internship_with_supervisor(token):
    df_stages_with_supervisor = stages_tools.get_stages_with_supervisorId(token)
    return df_stages_with_supervisor


def update_table_stages_with_supervisor(nom_promo, token):
    try:
        df = stages_tools.get_stages_with_supervisorId(token)
    except RequestException as exc:
        return html.Div(app_tools.api_error_message(exc), className="alert alert-danger")

    if not _is_nonempty_df(df):
        return html.P("Aucune donnée")
    if nom_promo and "promo" in df.columns:
        df = df[df["promo"] == nom_promo]

    if df.empty:
        return html.P("Aucune donnée")

    intervenant_options = get_teachers(token)

    table_stages_with_supervisor = dash_table.DataTable(
        id="table_stages_with_supervisor",
        columns=[{"name": i, "id": i} for i in df.columns]
        + [
            {
                "name": "nouveau_tuteur",
                "id": "nouveau_tuteur",
                "editable": True,
                "presentation": "dropdown",
            }
        ],
        editable=True,
        sort_action="native",
        sort_mode="multi",
        data=df.to_dict("records"),
        row_deletable=True,
        dropdown={
            "nouveau_tuteur": {
                "options": intervenant_options,
                "clearable": True,
            }
        },
        style_cell_conditional=[
            {
                "if": {
                    "column_id": "id_stage",
                },
                "display": "None",
            },
            {
                "if": {
                    "column_id": "id_etudiant",
                },
                "display": "None",
            },
        ],
    )
    return table_stages_with_supervisor


def get_internship_without_supervisor(token):
    df_stages_without_supervisor = stages_tools.get_stages_without_supervisorId(token)
    return df_stages_without_supervisor


def update_table_stages_without_supervisor(nom_promo, token):
    try:
        df = stages_tools.get_stages_without_supervisorId(token)
    except RequestException as exc:
        return html.Div(app_tools.api_error_message(exc), className="alert alert-danger")

    if not _is_nonempty_df(df):
        return html.P("Aucune donnée")
    if nom_promo and "promo" in df.columns:
        df = df[df["promo"] == nom_promo]

    if df.empty:
        return html.P("Aucune donnée")

    intervenant_options = get_teachers(token)

    table_stages_without_supervisor = dash_table.DataTable(
        id="table_stages_without_supervisor",
        columns=[{"name": i, "id": i} for i in df.columns]
        + [
            {
                "name": "nouveau_tuteur",
                "id": "nouveau_tuteur",
                "editable": True,
                "presentation": "dropdown",
            }
        ],
        editable=True,
        sort_action="native",
        sort_mode="multi",
        data=df.to_dict("records"),
        row_deletable=True,
        dropdown={
            "nouveau_tuteur": {
                "options": intervenant_options,
                "clearable": True,
            }
        },
        style_cell_conditional=[
            {
                "if": {
                    "column_id": "id_stage",
                },
                "display": "None",
            },
            {
                "if": {
                    "column_id": "id_etudiant",
                },
                "display": "None",
            },
        ],
    )
    return table_stages_without_supervisor


def get_students_without_internship(token):
    try:
        df_students_without_stage = stages_tools.get_students_without_stage(token)
    except RequestException:
        return {}
    if not _is_nonempty_df(df_students_without_stage) or not {
        "nom",
        "prenom",
        "id_etudiant",
    }.issubset(df_students_without_stage.columns):
        return {}
    df_students_without_stage.sort_values(by=["nom"], ascending=True, inplace=True)
    # liste des étudiants sans stage
    etudiants_sans_stage_label = (
        df_students_without_stage["nom"].map(str)
        + " "
        + df_students_without_stage["prenom"].map(str)
    )
    return dict(
        zip(
            etudiants_sans_stage_label.tolist(),
            df_students_without_stage["id_etudiant"].tolist(),
        )
    )


def update_table_students_without_internship(nom_promo, token):
    try:
        df = stages_tools.get_students_without_stage(token)
    except RequestException as exc:
        return html.Div(app_tools.api_error_message(exc), className="alert alert-danger")

    if not _is_nonempty_df(df):
        return html.P("Aucune donnée")
    if nom_promo and "promo" in df.columns:
        df = df[df["promo"] == nom_promo]

    if df.empty:
        return html.P("Aucune donnée")

    table_students_without_stage = dash_table.DataTable(
        id="table_students_without_stage",
        columns=[{"name": i, "id": i} for i in df.columns],
        editable=False,
        sort_action="native",
        sort_mode="multi",
        data=df.to_dict("records"),
        row_deletable=False,
        style_cell_conditional=[
            {
                "if": {
                    "column_id": "id_etudiant",
                },
                "display": "None",
            }
        ],
    )
    return table_students_without_stage


def update_pie_chart(token, nom_promo=None):
    if token:
        try:
            df_stages_with_supervisor = get_internship_with_supervisor(token)
            df_stages_without_supervisor = get_internship_without_supervisor(token)
            df_students_without_stage = stages_tools.get_students_without_stage(token)
        except RequestException as exc:
            return html.Div(app_tools.api_error_message(exc), className="alert alert-danger")

        dfs = [
            df if isinstance(df, pd.DataFrame) else pd.DataFrame()
            for df in (
                df_stages_with_supervisor,
                df_stages_without_supervisor,
                df_students_without_stage,
            )
        ]
        if nom_promo:
            dfs = [
                df[df["promo"] == nom_promo] if not df.empty and "promo" in df.columns else df
                for df in dfs
            ]
        avec_stage_avec_tuteur, avec_stage_sans_tuteur, sans_stage = (len(df) for df in dfs)
        if avec_stage_avec_tuteur == 0 and avec_stage_sans_tuteur == 0 and sans_stage == 0:
            return html.P("Aucune donnée")

        fig_values = [avec_stage_avec_tuteur, avec_stage_sans_tuteur, sans_stage]
    else:
        fig_values = [0, 0, 1]
    fig_labels = ["Avec Stage et tuteur", "Avec Stage, sans tuteur", "Sans Stage"]

    # Création du pie chart
    fig = go.Figure(data=[go.Pie(labels=fig_labels, values=fig_values, hole=0.3)])

    # Personnalisation du pie chart
    fig.update_traces(marker=dict(colors=["#00FF00", "#0000FF", "#FF0000"]))
    fig.update_layout(title_text="Répartition des étudiants avec ou sans stage")

    return dcc.Graph(id="pie_chart", figure=fig)
