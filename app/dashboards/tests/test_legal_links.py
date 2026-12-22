"""Les pages légales du web sont atteignables depuis chaque écran de Dash, connecté ou non."""

import pytest

from main_app import render_legal_links


def test_each_link_opens_a_page_of_the_web(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRONT_PHP_URL", "https://www.example.invalid")
    links = [entry.children for entry in render_legal_links().children.children]
    assert [link.href for link in links] == [
        "https://www.example.invalid/mentions-legales",
        "https://www.example.invalid/confidentialite",
        "https://www.example.invalid/accessibilite",
    ]
    assert all(link.children and link.target == "_top" for link in links)
