"""Parcours Playwright de bout en bout : anonyme puis chaque compte de démonstration."""

import os
from collections.abc import Iterator
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import Browser, Page, sync_playwright

from accounts import DEMO_ACCOUNTS, TEST_PASSWORD, DemoAccount
from guards import PageWatcher
from walkthrough import login, logout, visit_anonymous, walk_dash_menu, walk_web_menu

WEB_URL = os.environ.get("E2E_WEB_URL", "").strip()
MODE = os.environ.get("E2E_MODE", "local").strip().lower()
DOMAIN = os.environ.get("E2E_DOMAIN", "").strip()

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not WEB_URL, reason="E2E_WEB_URL not set (no live instance)"),
]


def _chromium_args() -> list[str]:
    if MODE == "domain" and DOMAIN:
        return [f"--host-resolver-rules=MAP *.{DOMAIN} 127.0.0.1,MAP {DOMAIN} 127.0.0.1"]
    return []


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        launched = playwright.chromium.launch(headless=True, args=_chromium_args())
        try:
            yield launched
        finally:
            launched.close()


@pytest.fixture
def watched_page(browser: Browser) -> Iterator[tuple[Page, PageWatcher]]:
    context = browser.new_context(ignore_https_errors=True)
    page = context.new_page()
    watcher = PageWatcher()
    watcher.attach(page)
    try:
        yield page, watcher
    finally:
        context.close()


def test_anonymous_visitor(watched_page: tuple[Page, PageWatcher]) -> None:
    page, watcher = watched_page
    visit_anonymous(page, WEB_URL, watcher)


@pytest.mark.parametrize("account", DEMO_ACCOUNTS, ids=lambda acc: acc.email)
def test_demo_account_walkthrough(
    account: DemoAccount, watched_page: tuple[Page, PageWatcher]
) -> None:
    page, watcher = watched_page
    assert urlsplit(WEB_URL).scheme in ("http", "https")
    login(page, WEB_URL, account.email, TEST_PASSWORD, watcher)
    walk_web_menu(page, WEB_URL, account.email, watcher)
    walk_dash_menu(page, WEB_URL, account.email, watcher)
    logout(page, WEB_URL, account.email, watcher)
