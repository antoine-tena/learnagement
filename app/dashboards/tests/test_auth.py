"""Les tableaux de bord n'acceptent que le jeton signé par l'API, et n'en journalisent rien de personnel."""

import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth

SIGNING_KEY = os.environ["JWT_SIGNING_KEY"]
PAYLOAD = {
    "id": 1,
    "login": "etudiant.demo@example.org",
    "email": "etudiant.demo@example.org",
    "firstname": "Étudiant",
    "lastname": "Démo",
}


def signed_token(key: str) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=5)
    return jwt.encode({**PAYLOAD, "exp": expires}, key, algorithm="HS256")


def test_token_signed_by_the_api_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SIGNING_KEY", SIGNING_KEY)
    assert auth.decode_token(signed_token(SIGNING_KEY))["id"] == 1


def test_token_signed_with_another_key_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SIGNING_KEY", SIGNING_KEY)
    assert not auth.is_token_valid(signed_token("une-autre-cle-forgee-par-un-attaquant"))


def test_token_without_expiry_is_refused() -> None:
    forged = jwt.encode(PAYLOAD, SIGNING_KEY, algorithm="HS256")
    assert not auth.is_token_valid(forged)


def test_expired_token_is_refused() -> None:
    expired = jwt.encode(
        {**PAYLOAD, "exp": datetime.now(UTC) - timedelta(hours=1)}, SIGNING_KEY, algorithm="HS256"
    )
    assert not auth.is_token_valid(expired)


def test_missing_token_is_refused() -> None:
    assert not auth.is_token_valid(None)
    assert not auth.is_token_valid("")


def test_no_start_without_signing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JWT_SIGNING_KEY", raising=False)
    with pytest.raises(RuntimeError, match="absente"):
        auth._load_signing_key()


def test_no_start_with_a_short_signing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SIGNING_KEY", "x" * 31)
    with pytest.raises(RuntimeError, match="trop courte"):
        auth._load_signing_key()
    monkeypatch.setenv("JWT_SIGNING_KEY", "x" * 32)
    assert auth._load_signing_key() == "x" * 32


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("token.data", {"token.data"}),
        (
            "..page-content.children...token.data...role.data..",
            {"page-content.children", "token.data", "role.data"},
        ),
        ("..a.children@abc123...b.data..", {"a.children", "b.data"}),
        ("mytoken.data", {"mytoken.data"}),
        ("", set()),
    ],
)
def test_callback_outputs(output: str, expected: set[str]) -> None:
    assert auth.callback_outputs(output) == expected


def test_decoded_token_logs_no_personal_data(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("JWT_SIGNING_KEY", SIGNING_KEY)
    with caplog.at_level("DEBUG"):
        auth.decode_token(signed_token(SIGNING_KEY))
    assert "example.org" not in caplog.text
    assert "Démo" not in caplog.text


def test_oidc_rs256_token_accepted_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    monkeypatch.setenv("OIDC_CLIENT_ID", "learnagement-web")
    monkeypatch.setattr(
        auth,
        "_jwk_client",
        lambda _url: SimpleNamespace(
            get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
        ),
    )
    token = jwt.encode(
        {
            "sub": "user-uuid",
            "preferred_username": "alice",
            "iss": "https://learn.example.org/auth/realms/learnagement",
            "aud": "learnagement-web",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )
    decoded = auth.decode_token(token)
    assert decoded["preferred_username"] == "alice"


def test_oidc_rs256_token_refused_when_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setenv("OIDC_ENABLED", "false")
    token = jwt.encode(
        {"sub": "user-uuid", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        private_key,
        algorithm="RS256",
    )
    assert not auth.is_token_valid(token)


def test_alg_none_token_is_refused_when_oidc_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    unsigned = jwt.encode(
        {"sub": "user-uuid", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        key="",
        algorithm="none",
    )
    assert not auth.is_token_valid(unsigned)


def _make_dash_client() -> auth.FlaskAuth:
    from dash import html

    app = auth.FlaskAuth(__name__)
    app.server.secret_key = SIGNING_KEY
    app.layout = html.Div()
    return app


def test_dash_logout_redirects_to_php_logout_even_with_oidc(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FRONT_PHP_URL", "https://learn.example.org/")
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    client = _make_dash_client().server.test_client()
    client.set_cookie(auth.TOKEN_COOKIE, "dummy-token")
    with client.session_transaction() as sess:
        sess["token"] = "dummy-token"

    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"] == "https://learn.example.org/logout"
    set_cookie = response.headers.get("Set-Cookie", "")
    assert "Max-Age=0" in set_cookie or "Expires=" in set_cookie
    with client.session_transaction() as sess:
        assert "token" not in sess


def test_dash_logout_falls_back_to_oidc_without_front_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FRONT_PHP_URL", raising=False)
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement/")
    client = _make_dash_client().server.test_client()

    response = client.get("/logout")
    assert response.status_code == 302
    assert (
        response.headers["Location"]
        == "https://learn.example.org/auth/realms/learnagement/protocol/openid-connect/logout"
    )


def test_dash_logout_falls_back_to_root_without_front_url_or_oidc(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FRONT_PHP_URL", raising=False)
    monkeypatch.setenv("OIDC_ENABLED", "false")
    client = _make_dash_client().server.test_client()

    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"] == "/"
