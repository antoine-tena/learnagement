"""Ajout d'étudiants : rendu des rapports et logique des callbacks (sans Dash)."""

import base64
import json

from dash import html, dash_table
import dash_bootstrap_components as dbc

import app_tools
from .. import data as etudiants_tools

# Modèle téléchargeable du fichier JSON standardisé (schema_version 1.0)
TEMPLATE = {
    "schema_version": "1.0",
    "promo": "IDU FISE 4 Annecy",
    "etudiants": [
        {"nom": "Dupont", "prenom": "Alice", "mail": "alice.dupont@etu.univ-smb.fr"},
        {
            "nom": "Martin",
            "prenom": "Bob",
            "mail": "bob.martin@etu.univ-smb.fr",
            "promo": "SEA FISE 3 Annecy",
        },
    ],
}
PREVIEW_KEYS = ("nom", "prenom", "mail", "id_promo", "promo")


#################################
# Helpers
#################################


def get_promo_options(token):
    df = app_tools.get_promos(token)
    if df.empty:
        return []
    options = [{"label": row["promo"], "value": int(row["id_promo"])} for _, row in df.iterrows()]
    return sorted(options, key=lambda o: o["label"])


def rows_table(rows):
    return dash_table.DataTable(
        columns=[
            {"name": "Ligne", "id": "ligne"},
            {"name": "Mail", "id": "mail"},
            {"name": "Message", "id": "message"},
        ],
        data=[{"ligne": r["index"] + 1, "mail": r["mail"], "message": r["message"]} for r in rows],
        page_size=10,
        style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto"},
    )


def render_report(report):
    total, errors, skipped = report["total"], report["errors"], report["skipped"]
    if report["dry_run"]:
        head = (
            f"Simulation : {report['creatable']}/{total} étudiant(s) importable(s), "
            f"{len(skipped)} ignoré(s), {len(errors)} erreur(s). Rien n'a été écrit."
        )
        color = "warning" if errors else "info"
    elif report["committed"]:
        head = f"{report['created']} étudiant(s) créé(s), {len(skipped)} ignoré(s)."
        color = "success"
    else:
        head = (
            f"Import annulé, aucune écriture : {len(errors)} erreur(s) sur {total}."
            if errors
            else "Rien à créer."
        )
        color = "danger" if errors else "info"

    parts = [dbc.Alert(head, color=color)]
    if errors:
        parts += [html.H5("Erreurs"), rows_table(errors)]
    if skipped:
        parts += [html.H5("Ignorés"), rows_table(skipped)]
    return html.Div(parts)


def render_errors(messages):
    return dbc.Alert([html.Div(m) for m in messages], color="danger")


#################################
# Logique des callbacks (fonctions simples, testables sans Dash)
#################################


def handle_upload(contents, filename):
    """-> (payload, lignes d'aperçu, message)"""
    try:
        data = json.loads(base64.b64decode(contents.split(",", 1)[1]).decode("utf-8-sig"))
    except ValueError as e:  # base64, UTF-8 et JSON héritent tous de ValueError
        return None, [], dbc.Alert(f"Fichier illisible : {e}", color="danger")

    if isinstance(data, list):  # tolère une liste nue
        data = {"etudiants": data}
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("etudiants"), list)
        or not data["etudiants"]
    ):
        return (
            None,
            [],
            dbc.Alert(
                'Format invalide : objet JSON avec une liste non vide "etudiants" attendu.',
                color="danger",
            ),
        )

    preview = [
        {"ligne": i + 1, **{k: s.get(k) for k in PREVIEW_KEYS}}
        for i, s in enumerate(data["etudiants"])
        if isinstance(s, dict)
    ]
    return (
        data,
        preview,
        dbc.Alert(f"{filename} : {len(data['etudiants'])} étudiant(s) lu(s).", color="secondary"),
    )


def handle_import(token, payload, default_promo, skip_existing, dry_run):
    if not payload:
        return dbc.Alert("Chargez d'abord un fichier JSON valide.", color="danger")

    body = dict(payload)
    if default_promo is not None:  # le choix explicite de l'interface remplace la promo du fichier
        body["id_promo"] = default_promo
        body.pop("promo", None)

    report, errors = etudiants_tools.import_students(token, body, dry_run, bool(skip_existing))
    return render_errors(errors) if errors else render_report(report)


def handle_add_single(token, nom, prenom, mail, id_promo):
    """-> (message, vider_les_champs)"""
    if not all([nom, prenom, mail]) or id_promo is None:
        return dbc.Alert("Nom, prénom, mail et promotion sont obligatoires.", color="danger"), False

    report, errors = etudiants_tools.add_student(token, nom, prenom, mail, id_promo)
    if errors:
        return render_errors(errors), False
    if report["committed"]:
        return dbc.Alert(f"{prenom} {nom} créé(e).", color="success"), True
    return render_errors([e["message"] for e in report["errors"]] or ["Étudiant non créé."]), False
