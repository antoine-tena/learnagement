"""Tests unitaires du modèle Python Dash."""

import base64
import json

from app import build_layout, create_app, decode_project_token_payload


def test_decode_project_token_payload() -> None:
    payload = base64.urlsafe_b64encode(
        json.dumps({"login": "jdupont", "id": 42, "project": "mes-absences"}).encode("utf-8")
    ).decode("ascii").rstrip("=")
    decoded = decode_project_token_payload(f"hdr.{payload}.sig")
    assert decoded is not None
    assert decoded["id"] == 42


def test_build_layout_renders_absences() -> None:
    div = build_layout([{"code_module": "INFO301", "schedule": "2026-10-01T08:00"}], "jdupont")
    assert "jdupont" in str(div.children[0].children)


def test_app_starts_outside_a_request() -> None:
    assert create_app().layout is not None
