"""Le jeton arrive par le cookie lnm_token ; jamais par l'URL, ni dans les liens, ni dans les logs."""

import logging
import os
import sys
import time

import jwt
import pytest

os.environ.setdefault("ENV", "dev")
os.environ.setdefault("SESSION_TIMEOUT", "3600")
os.environ.setdefault("INSTANCE_URL", "http://learn.test")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main
from auth import SECRET_KEY as SIGNING_KEY
from identity import current_identity

COOKIE = "lnm_token"
URL_TOKEN = "abc-url-token"


def _token(roles=("enseignant",), lifetime=600):
    payload = {"id": 7, "roles": list(roles), "exp": int(time.time()) + lifetime}
    return jwt.encode(payload, SIGNING_KEY, algorithm="HS256")


def _hrefs(component):
    found = []
    stack = [component]
    while stack:
        node = stack.pop()
        href = getattr(node, "href", None)
        if href:
            found.append(href)
        children = getattr(node, "children", None)
        stack.extend(
            children if isinstance(children, list) else [children] if children is not None else []
        )
    return found


def _request(cookie=None, query=""):
    headers = {"Cookie": f"{COOKIE}={cookie}"} if cookie else {}
    return main.server.test_request_context(f"/enseignant/{query}", headers=headers)


def test_sidebar_links_carry_no_token():
    hrefs = _hrefs(main.render_sidebar("enseignant"))
    section_links = [href for href in hrefs if href.startswith("/enseignant/")]
    assert section_links
    assert not [href for href in hrefs if "token" in href or "?" in href]


def test_token_is_read_from_cookie():
    token = _token()
    with _request(cookie=token):
        assert current_identity() == (token, 7, "enseignant")


def test_token_in_query_string_is_ignored(caplog):
    caplog.set_level(logging.DEBUG)
    with _request(query=f"?jwt_token={URL_TOKEN}"):
        _page, is_session_ready = main.render_page("http://learn.test/enseignant/", "/enseignant/")
        with pytest.raises(jwt.InvalidTokenError):
            current_identity()
    assert is_session_ready is False
    assert URL_TOKEN not in caplog.text


def test_query_token_does_not_replace_cookie():
    cookie_token = _token(roles=("etudiant",))
    with _request(cookie=cookie_token, query=f"?jwt_token={URL_TOKEN}"):
        assert current_identity().token == cookie_token


@pytest.mark.parametrize("cookie", [None, "", _token(lifetime=-3600)])
def test_missing_or_expired_cookie_sends_back_to_login(cookie):
    with _request(cookie=cookie):
        page, is_session_ready = main.render_page("http://learn.test/enseignant/", "/enseignant/")
    assert is_session_ready is False
    assert any(href.endswith("/logout") for href in _hrefs(page))
