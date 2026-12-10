"""Fonctions de parcours des pages web et Dash."""

from urllib.parse import urljoin, urlsplit

from playwright.sync_api import Page

from guards import PageWatcher

DASH_SETTLE_TIMEOUT_MS = 15_000
WEB_SKIP_SUBSTRINGS = ("/logout", "/dashboard/python", "/dashboard/nextjs")
DASH_SKIP_LABELS = frozenset({"PHP Dashboard", "NextJS Dashboard", "Déconnexion"})


def _same_origin(base_url: str, target_url: str) -> bool:
    base = urlsplit(base_url)
    target = urlsplit(target_url)
    return (target.scheme, target.netloc) == (base.scheme, base.netloc)


def _visit(page: Page, url: str, watcher: PageWatcher, label: str, *, authenticated: bool) -> None:
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=DASH_SETTLE_TIMEOUT_MS)
    watcher.assert_clean(page, label, authenticated=authenticated)


def visit_anonymous(page: Page, web_url: str, watcher: PageWatcher) -> None:
    """Visite la page d'accueil, ses liens publics et la page de connexion en anonyme."""
    _visit(page, web_url, watcher, "anon:/", authenticated=False)
    hrefs = page.eval_on_selector_all(
        "a[href]",
        "els => els.map(e => e.getAttribute('href')).filter(Boolean)",
    )
    seen = {web_url.rstrip("/")}
    for href in hrefs:
        target = urljoin(page.url, href)
        normalized = target.rstrip("/")
        if normalized in seen or not _same_origin(web_url, target):
            continue
        if any(skip in target for skip in ("/logout", "/dashboard")):
            continue
        seen.add(normalized)
        _visit(page, target, watcher, f"anon:{href}", authenticated=False)
    _visit(page, urljoin(web_url, "/login"), watcher, "anon:/login", authenticated=False)


def login(page: Page, web_url: str, email: str, password: str, watcher: PageWatcher) -> None:
    """Connecte un compte local via `/login`."""
    page.goto(urljoin(web_url, "/login"), wait_until="domcontentloaded")
    page.fill("#email", email)
    page.fill("#password", password)
    with page.expect_navigation(wait_until="domcontentloaded"):
        page.click('form button[type="submit"]')
    page.wait_for_load_state("networkidle", timeout=DASH_SETTLE_TIMEOUT_MS)
    assert "/login" not in urlsplit(page.url).path, f"Login failed for {email}: still on {page.url}"
    watcher.assert_clean(page, f"{email}:post-login", authenticated=True)


def walk_web_menu(page: Page, web_url: str, email: str, watcher: PageWatcher) -> None:
    """Parcourt chaque entrée du menu latéral du front PHP."""
    for toggle in page.locator("aside#separator-sidebar [data-collapse-toggle]").all():
        toggle.click()
    hrefs: list[str] = page.eval_on_selector_all(
        "aside#separator-sidebar a[href]",
        "els => els.map(e => e.getAttribute('href')).filter(Boolean)",
    )
    targets: list[str] = []
    seen: set[str] = set()
    for href in hrefs:
        if href == "#" or any(skip in href for skip in WEB_SKIP_SUBSTRINGS):
            continue
        target = urljoin(web_url, href)
        if target not in seen:
            seen.add(target)
            targets.append(target)
    assert targets, f"No web menu entries found for {email}"
    for target in targets:
        _visit(page, target, watcher, f"{email}:web:{target}", authenticated=True)


def _wait_dash_settled(page: Page) -> None:
    page.wait_for_selector("#sidebar", timeout=DASH_SETTLE_TIMEOUT_MS)
    page.wait_for_selector("#page-content", timeout=DASH_SETTLE_TIMEOUT_MS)
    page.wait_for_function(
        "() => document.querySelectorAll('._dash-loading').length === 0",
        timeout=DASH_SETTLE_TIMEOUT_MS,
    )


def walk_dash_menu(page: Page, web_url: str, email: str, watcher: PageWatcher) -> None:
    """Entre dans Dash via `/dashboard/python` puis parcourt chaque entrée du menu Dash."""
    page.goto(urljoin(web_url, "/dashboard/python"), wait_until="domcontentloaded")
    _wait_dash_settled(page)
    watcher.assert_clean(page, f"{email}:dash:entry", authenticated=True)

    entries: list[tuple[str, str]] = page.eval_on_selector_all(
        "#sidebar a.menu-item[href]",
        "els => els.map(e => [e.innerText.trim(), e.getAttribute('href')]).filter(x => x[1])",
    )
    dash_targets = [
        (label, urljoin(page.url, href)) for label, href in entries if label not in DASH_SKIP_LABELS
    ]
    assert dash_targets, f"No Dash menu entries found for {email}"
    for label, target in dash_targets:
        page.goto(target, wait_until="domcontentloaded")
        _wait_dash_settled(page)
        watcher.assert_clean(page, f"{email}:dash:{label}", authenticated=True)


def logout(page: Page, web_url: str, email: str, watcher: PageWatcher) -> None:
    """Déconnecte la session courante."""
    _visit(page, urljoin(web_url, "/logout"), watcher, f"{email}:logout", authenticated=False)
