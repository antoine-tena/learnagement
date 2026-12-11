"""Tests unitaires des garde-fous E2E (exécutables sans instance ni navigateur)."""

from guards import has_no_token_page, has_token_in_url


def test_detects_token_in_url_query() -> None:
    assert has_token_in_url("https://www.example.org/dash/etudiant/?token=abc.def.ghi")
    assert has_token_in_url("https://localhost:18443/?access_token=secret")
    assert not has_token_in_url("https://www.example.org/dashboard")


def test_detects_no_token_page_text() -> None:
    assert has_no_token_page("No Token, session closed, connection required.")
    assert not has_no_token_page("Bienvenue sur votre tableau de bord")
