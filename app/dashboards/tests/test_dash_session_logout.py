"""Après la déconnexion PHP (cookie lnm_token effacé), les callbacks Dash doivent être refusés,
même si la session Flask garde encore un jeton valide."""

import os
import sys
import time

import jwt
import pytest

SIGNING_KEY = "k" * 40
os.environ["JWT_SIGNING_KEY"] = SIGNING_KEY
os.environ.setdefault("SESSION_TIMEOUT", "3600")
os.environ["INSTANCE_URL"] = "http://learn.test"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main  # noqa: E402
from auth import TOKEN_COOKIE, token_from_cookie  # noqa: E402

# Un callback quelconque, autre que render_page (qui écrit token.data et est exempté)
CALLBACK = {
    "output": "sidebar.children",
    "outputs": {"id": "sidebar", "property": "children"},
    "inputs": [],
    "state": [],
    "changedPropIds": [],
}


def _token(lifetime=600):
    payload = {"id": 7, "roles": ["enseignant"], "exp": int(time.time()) + lifetime}
    return jwt.encode(payload, SIGNING_KEY, algorithm="HS256")


def _callback_status(session_token, cookie=None):
    """Statut renvoyé par le contrôle d'accès Dash (before_request) pour un callback,
    avec ce jeton en session Flask et ce cookie lnm_token. 200 = laissé passer."""
    headers = {"Cookie": f"{TOKEN_COOKIE}={cookie}"} if cookie is not None else {}
    with main.server.test_request_context(
        "/_dash-update-component", method="POST", json=CALLBACK, headers=headers
    ):
        main.session["token"] = session_token
        response = main.server.preprocess_request()
        return 200 if response is None else response[1]


# --- token_from_cookie ----------------------------------------------------------


@pytest.mark.parametrize(
    "headers, expected",
    [
        ({"Cookie": f"{TOKEN_COOKIE}=abc"}, "abc"),
        ({"Cookie": f"{TOKEN_COOKIE}="}, None),  # cookie vidé par le logout PHP
        ({}, None),  # pas de cookie
        ({"Cookie": "autre=abc"}, None),  # autre cookie seulement
    ],
)
def test_token_from_cookie(headers, expected):
    with main.server.test_request_context("/enseignant/?jwt_token=url", headers=headers):
        assert token_from_cookie() == expected


# --- session Dash après déconnexion PHP ------------------------------------------


def test_callback_allowed_while_cookie_present():
    token = _token()
    assert _callback_status(token, cookie=token) == 200


def test_callback_refused_after_php_logout():
    # setTokenCookie('', time() - 3600) : le navigateur n'envoie plus lnm_token
    assert _callback_status(_token(), cookie=None) == 204


def test_callback_refused_when_cookie_emptied():
    assert _callback_status(_token(), cookie="") == 204


def test_session_token_is_no_fallback_for_a_bad_cookie():
    assert _callback_status(_token(), cookie="pas-un-jwt") == 204


def test_callback_refused_when_cookie_token_expired():
    assert _callback_status(_token(), cookie=_token(lifetime=-3600)) == 204
