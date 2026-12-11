"""Tests de la préversion APC et de la coupure de l'assistant (learnagement#T-75)."""

from pathlib import Path

import dash
import pytest

from apc_dash import apc20_chatbot_backend, apc_hub

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(autouse=True, scope="module")
def _dash_config() -> None:
    """Initialise la configuration globale Dash (requests_pathname_prefix) pour get_relative_path."""
    dash.Dash(__name__)


def test_student_hub_hides_assistant_tabs_and_shows_preview_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APC_ASSISTANT_ENABLED", "false")

    navbar, content = apc_hub._render_apc_hub("/etudiant/apc20_hub", "")
    hrefs = [link.href for link in navbar]
    rendered_nav = str(navbar)

    assert all("orientation_rag" not in href and "chatbot" not in href for href in hrefs)
    assert "Assistant orientation" not in rendered_nav
    assert any("reseau" in href for href in hrefs)
    assert "Préversion" in str(content)


def test_student_hub_redirects_assistant_url_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APC_ASSISTANT_ENABLED", "false")

    navbar, content = apc_hub._render_apc_hub("/etudiant/apc20_hub/orientation_rag", "")
    assert "Assistant orientation" not in str(navbar)
    assert "Préversion" in str(content)


def test_chatbot_backend_makes_no_http_request_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APC_ASSISTANT_ENABLED", "false")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_should_not_be_used")

    def fail_post(*args: object, **kwargs: object) -> object:
        raise AssertionError("Aucune requête HTTP ne doit partir quand l'assistant est coupé.")

    monkeypatch.setattr(apc20_chatbot_backend.http, "post", fail_post)

    reply = apc20_chatbot_backend.process_message("Bonjour ?", [], "jeton")
    assert "indisponible" in reply.lower()


def test_student_hub_keeps_all_tabs_when_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APC_ASSISTANT_ENABLED", "true")

    navbar, content = apc_hub._render_apc_hub("/etudiant/apc20_hub", "")
    hrefs = [link.href for link in navbar]

    assert any("orientation_rag" in href for href in hrefs)
    assert "Assistant orientation" in str(navbar)
    assert "Préversion" not in str(content)


def test_env_templates_declare_apc_assistant_and_groq_key() -> None:
    skeleton = (REPO_ROOT / "deploy/env.skeleton").read_text(encoding="utf-8")
    env_dev = (REPO_ROOT / "deploy/env.dev").read_text(encoding="utf-8")
    env_prod = (REPO_ROOT / "deploy/env.prod").read_text(encoding="utf-8")

    assert "APC_ASSISTANT_ENABLED=true" in skeleton
    assert "GROQ_API_KEY=\n" in skeleton
    assert "APC_ASSISTANT_ENABLED=true" in env_dev
    assert "APC_ASSISTANT_ENABLED=false" in env_prod
    assert "GROQ_API_KEY" not in env_prod
