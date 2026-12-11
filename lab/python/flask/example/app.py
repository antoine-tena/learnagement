"""Exemple complet : application Flask branchée sur l'API Learnagement."""

import base64
import html
import json
import os
from typing import Any

import requests
from flask import Flask, request


def decode_project_token_payload(token: str) -> dict[str, Any] | None:
    """Décode la charge utile du jeton court `X-Project-Token` transmis par Traefik."""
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
    """Appelle `GET /etudiants/{id_etudiant}/absences` avec le jeton court."""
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


def create_app() -> Flask:
    """Initialise l'application Flask d'exemple."""
    app = Flask(__name__)

    @app.get("/")
    def index() -> str:
        token = request.headers.get("X-Project-Token", "")
        payload = decode_project_token_payload(token) if token else None
        if not payload or "id" not in payload:
            return "<h1>Mes absences</h1><p>Session invité.</p>"
        api_url = os.getenv("LEARNAGEMENT_API_URL", "http://localhost:4000")
        project_name = os.getenv("LEARNAGEMENT_PROJECT_NAME", "exemple-flask")
        absences = fetch_student_absences(int(payload["id"]), token, api_url, project_name)
        login = html.escape(str(payload.get("login", "étudiant")))
        items = "".join(
            f"<li>{html.escape(str(r.get('code_module', '')))} — "
            f"{html.escape(str(r.get('schedule', '')))}</li>"
            for r in absences
        )
        body = f"<ul>{items}</ul>" if items else "<p>Aucune absence enregistrée.</p>"
        return f"<!doctype html><html lang='fr'><body><h1>Mes absences ({login})</h1>{body}</body></html>"

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000)
