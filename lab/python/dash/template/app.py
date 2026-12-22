"""Application Dash modèle : affiche les absences de l'étudiant connecté."""

import base64
import json
import os
from typing import Any

import requests
from dash import Dash, html
from flask import has_request_context, request


def decode_project_token_payload(token: str) -> dict[str, Any] | None:
    """Décode la charge utile du jeton `X-Project-Token` transmis par Traefik."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    padded = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def fetch_student_absences(
    student_id: int, token: str, api_url: str, project_name: str
) -> list[dict[str, Any]]:
    """Appelle `GET /etudiants/{id_etudiant}/absences` avec `X-Project-Token`."""
    url = f"{api_url.rstrip('/')}/etudiants/{student_id}/absences"
    cert = os.getenv("SSL_CERT_FILE") or True
    try:
        resp = requests.get(
            url,
            headers={"Authorization": f"Bearer {token}", "X-Project-Name": project_name},
            verify=cert,
            timeout=5,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        return data if isinstance(data, list) else []
    except requests.RequestException:
        return []


def build_layout(absences: list[dict[str, Any]], login: str) -> html.Div:
    """Construit la vue Dash des absences."""
    items = [
        html.Li(f"{row.get('code_module', '')} — {row.get('schedule', '')}")
        for row in absences
    ]
    body = html.Ul(items) if items else html.P("Aucune absence enregistrée.")
    return html.Div([html.H1(f"Mes absences ({login})"), body])


def create_app() -> Dash:
    """Initialise l'application Dash."""
    app = Dash(__name__)

    def layout() -> html.Div:
        # Dash appelle aussi `layout` au démarrage, hors de toute requête
        token = request.headers.get("X-Project-Token", "") if has_request_context() else ""
        payload = decode_project_token_payload(token) if token else None
        if not payload or "id" not in payload:
            return build_layout([], "invité")
        api_url = os.getenv("LEARNAGEMENT_API_URL", "http://localhost:4000")
        project_name = os.getenv("LEARNAGEMENT_PROJECT_NAME", "mes-absences")
        absences = fetch_student_absences(int(payload["id"]), token, api_url, project_name)
        return build_layout(absences, str(payload.get("login", "étudiant")))

    app.layout = layout
    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8050)
