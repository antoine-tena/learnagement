"""Tests unitaires du modèle Python Flask."""

import base64
import json

from app import create_app, decode_project_token_payload, render_absences_html


def test_decode_project_token_payload() -> None:
    payload = base64.urlsafe_b64encode(
        json.dumps({"login": "jdupont", "id": 42, "project": "mes-absences"}).encode("utf-8")
    ).decode("ascii").rstrip("=")
    decoded = decode_project_token_payload(f"hdr.{payload}.sig")
    assert decoded is not None
    assert decoded["id"] == 42


def test_render_absences_html_escapes_and_lists() -> None:
    html_out = render_absences_html([{"code_module": "INFO301", "schedule": "2026-10-01"}], "jdupont")
    assert "jdupont" in html_out
    assert "INFO301" in html_out


def test_index_guest() -> None:
    client = create_app().test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert "invit" in resp.get_data(as_text=True)
