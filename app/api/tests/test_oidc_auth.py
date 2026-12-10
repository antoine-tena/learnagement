"""Tests de l'authentification OpenID Connect (learnagement#T-83)."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

import core.oidc as oidc
from app import app
from models.user import UserInDB


@pytest.fixture(scope="module")
def rsa_keys() -> tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def _fake_db_user() -> UserInDB:
    return UserInDB(
        id=7,
        login="alice",
        prenom="Alice",
        nom="Martin",
        mail="alice@univ-smb.fr",
        ExplicitSecondaryK="alice",
        main_role="enseignant",
        roles=["connected_user", "enseignant", "resp_idu"],
        responsibilities=[{"type_objet": "filiere", "dimensions": {"filiere": "IDU"}}],
        password2update=False,
        password=None,
    )


def _sign_oidc_jwt(
    private_key: rsa.RSAPrivateKey,
    claims: dict[str, object],
) -> str:
    payload = {
        "iss": "https://learn.example.org/auth/realms/learnagement",
        "aud": "learnagement-web",
        "exp": datetime.now(UTC) + timedelta(minutes=10),
        "preferred_username": "alice",
        "email": "alice@univ-smb.fr",
        **claims,
    }
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": "test-kid"})


def test_token_oidc_disabled_returns_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OIDC_ENABLED", "false")
    client = TestClient(app)
    resp = client.post("/token-oidc", json={"id_token": "anything"})
    assert resp.status_code == 404


def test_token_oidc_uses_db_roles_not_idp_claims(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    private_key, public_key = rsa_keys
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    monkeypatch.setenv("OIDC_CLIENT_ID", "learnagement-web")

    fake_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _token: SimpleNamespace(key=public_key)
    )
    monkeypatch.setattr(oidc, "_jwk_client", lambda _url: fake_jwk_client)

    # Le jeton OIDC prétend avoir un rôle "administratif" dans l'annuaire, qui doit être ignoré.
    id_token = _sign_oidc_jwt(
        private_key,
        {"realm_access": {"roles": ["administratif"]}, "roles": ["administratif"]},
    )
    db_user = _fake_db_user()

    client = TestClient(app)
    with (
        patch("auth.authenticate.get_user", return_value=db_user),
        patch("auth.authenticate_tools.is_token_revoked", return_value=False),
    ):
        resp = client.post("/token-oidc", json={"id_token": id_token})

    assert resp.status_code == 200
    session_jwt = resp.json()["access_token"]
    decoded = jwt.decode(session_jwt, options={"verify_signature": False})
    assert decoded["login"] == "alice"
    assert decoded["roles"] == ["connected_user", "enseignant", "resp_idu"]
    assert "administratif" not in decoded["roles"]


def test_direct_oidc_bearer_token_loads_user_from_db(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    private_key, public_key = rsa_keys
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    monkeypatch.setenv("OIDC_CLIENT_ID", "learnagement-web")

    fake_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _token: SimpleNamespace(key=public_key)
    )
    monkeypatch.setattr(oidc, "_jwk_client", lambda _url: fake_jwk_client)

    bearer = _sign_oidc_jwt(private_key, {"jti": "oidc-jti-123"})
    db_user = _fake_db_user()

    client = TestClient(app)
    with (
        patch("api.dependencies.auth_deps.get_user", return_value=db_user) as mock_get_user,
        patch("auth.authenticate_tools.is_token_revoked", return_value=False),
    ):
        resp = client.get("/access_auth", headers={"Authorization": f"Bearer {bearer}"})

    assert resp.status_code == 200
    mock_get_user.assert_called_once_with("alice")
