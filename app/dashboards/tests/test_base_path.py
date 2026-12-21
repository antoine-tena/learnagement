"""Dash servi sous un chemin du web (`/dash/`) : ses liens, sa barrière d'accès, la sortie."""

import os
from http import HTTPStatus

import pytest

from auth import FlaskAuth
from core.urls import base_path, web_url
from dash import html

SIGNING_KEY = os.environ["JWT_SIGNING_KEY"]


@pytest.mark.parametrize(
    ("public_url", "expected"),
    [
        ("https://www.learn.example.org/dash", "/dash/"),
        ("https://learn.example.org:8050", "/"),
        ("", "/"),
    ],
)
def test_base_path_follows_the_public_url(
    monkeypatch: pytest.MonkeyPatch, public_url: str, expected: str
) -> None:
    monkeypatch.setenv("FRONT_DASH_URL", public_url)
    assert base_path() == expected


def test_web_url_is_used_as_it_is(monkeypatch: pytest.MonkeyPatch) -> None:
    """L'adresse publique porte déjà son protocole : rien ne se recompose devant."""
    monkeypatch.setenv("FRONT_PHP_URL", "https://serveur:10080")
    assert web_url("/logout") == "https://serveur:10080/logout"


def test_callbacks_stay_closed_under_a_path(monkeypatch: pytest.MonkeyPatch) -> None:
    import dash

    paths_globals = dash.get_relative_path.__globals__
    previous_config = paths_globals["CONFIG"]
    try:
        app = FlaskAuth(__name__, url_base_pathname="/dash/")
        app.server.secret_key = SIGNING_KEY
        app.layout = html.Div()

        response = app.server.test_client().post(
            "/dash/_dash-update-component", json={"output": "answer.children"}
        )

        assert response.status_code == HTTPStatus.NO_CONTENT
    finally:
        paths_globals["CONFIG"] = previous_config
