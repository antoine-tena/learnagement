"""La page de Dash est commune à tous : la visite d'une personne non connectée n'y touche pas."""

import importlib
from types import ModuleType

import pytest

URL = "https://www.learn.example.org/dash/etudiant/"


@pytest.fixture
def dashboards(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.setenv("SESSION_TIMEOUT", "3600")
    monkeypatch.setenv("ENV", "dev")
    return importlib.import_module("main")


def test_a_visit_without_token_keeps_the_shared_layout(dashboards: ModuleType) -> None:
    shared_layout = dashboards.app.layout

    with dashboards.server.test_request_context("/_dash-update-component"):
        dashboards.render_page(URL, "/etudiant/")

    assert dashboards.app.layout is shared_layout


def test_a_visit_without_token_is_asked_to_sign_in(dashboards: ModuleType) -> None:
    with dashboards.server.test_request_context("/_dash-update-component"):
        page_content, is_session_ready = dashboards.render_page(URL, "/etudiant/")

    assert "connection required" in str(page_content)
    assert is_session_ready is False
