"""Détection des erreurs 500, erreurs console, jetons dans l'URL et pages No Token."""

from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import ConsoleMessage, Page, Response

TOKEN_QUERY_KEYS = frozenset({"token", "jwt", "access_token", "id_token"})
NO_TOKEN_MARKER = "no token"


def has_token_in_url(url: str) -> bool:
    """Vrai si l'URL porte un jeton en paramètre de requête."""
    query = parse_qs(urlsplit(url).query)
    return any(key.lower() in TOKEN_QUERY_KEYS for key in query)


def has_no_token_page(body_text: str) -> bool:
    """Vrai si la page affiche l'erreur Dash « No Token »."""
    return NO_TOKEN_MARKER in body_text.lower()


@dataclass
class PageWatcher:
    """Écoute les réponses HTTP, erreurs console et redirections sur une page Playwright."""

    server_errors: list[str] = field(default_factory=list)
    console_errors: list[str] = field(default_factory=list)
    token_urls: list[str] = field(default_factory=list)

    def attach(self, page: Page) -> None:
        page.on("response", self._on_response)
        page.on("console", self._on_console)
        page.on("pageerror", self._on_pageerror)

    def _on_response(self, response: Response) -> None:
        if response.status >= 500:
            self.server_errors.append(f"{response.status} {response.url}")
        if has_token_in_url(response.url):
            self.token_urls.append(response.url)

    def _on_console(self, message: ConsoleMessage) -> None:
        if message.type == "error":
            self.console_errors.append(message.text)

    def _on_pageerror(self, error: Exception) -> None:
        self.console_errors.append(str(error))

    def reset(self) -> None:
        self.server_errors.clear()
        self.console_errors.clear()
        self.token_urls.clear()

    def assert_clean(self, page: Page, label: str, *, authenticated: bool) -> None:
        """Échoue si une erreur 500, console, jeton en URL ou page No Token est détectée."""
        if has_token_in_url(page.url):
            self.token_urls.append(page.url)
        failures: list[str] = []
        if self.server_errors:
            failures.append(f"HTTP >=500: {self.server_errors}")
        if self.console_errors:
            failures.append(f"Console errors: {self.console_errors}")
        if self.token_urls:
            failures.append(f"Token in URL: {self.token_urls}")
        if authenticated and has_no_token_page(page.inner_text("body")):
            failures.append("Displayed 'No Token' page while authenticated")
        self.reset()
        if failures:
            raise AssertionError(f"[{label}] " + " | ".join(failures))
