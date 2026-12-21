"""Tests de l'authentification OpenID Connect (learnagement#T-83)."""

from datetime import UTC, datetime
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
        "exp": datetime(2099, 1, 1, tzinfo=UTC),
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


def _configure_oidc(
    monkeypatch: pytest.MonkeyPatch,
    public_key: rsa.RSAPublicKey,
) -> None:
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    monkeypatch.setenv("OIDC_CLIENT_ID", "learnagement-web")
    fake_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _token: SimpleNamespace(key=public_key)
    )
    monkeypatch.setattr(oidc, "_jwk_client", lambda _url: fake_jwk_client)


def test_token_oidc_invalid_or_expired_returns_401(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    private_key, public_key = rsa_keys
    _configure_oidc(monkeypatch, public_key)
    expired = _sign_oidc_jwt(private_key, {"exp": datetime(2020, 1, 1, tzinfo=UTC)})
    client = TestClient(app)
    assert client.post("/token-oidc", json={"id_token": expired}).status_code == 401
    assert client.post("/token-oidc", json={"id_token": "not-a-jwt"}).status_code == 401


def test_token_oidc_missing_identifier_returns_401(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    private_key, public_key = rsa_keys
    _configure_oidc(monkeypatch, public_key)
    token = _sign_oidc_jwt(private_key, {"preferred_username": "", "email": ""})
    resp = TestClient(app).post("/token-oidc", json={"id_token": token})
    assert resp.status_code == 401


def test_token_oidc_unknown_user_without_groups_returns_403(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    private_key, public_key = rsa_keys
    _configure_oidc(monkeypatch, public_key)
    token = _sign_oidc_jwt(private_key, {"preferred_username": "inconnu"})
    with patch("auth.authenticate.get_user", return_value=None):
        resp = TestClient(app).post("/token-oidc", json={"id_token": token})
    assert resp.status_code == 403


def test_token_oidc_unknown_user_with_groups_provisions_via_cas(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    from models.token import Token

    private_key, public_key = rsa_keys
    _configure_oidc(monkeypatch, public_key)
    token = _sign_oidc_jwt(
        private_key,
        {
            "preferred_username": "nouveau",
            "given_name": "Jean",
            "family_name": "Dupont",
            "groups": ["cn=enseignants,ou=groups,dc=lnm,dc=fr"],
        },
    )
    expected = Token(access_token="provisioned-jwt", token_type="bearer")
    with (
        patch("auth.authenticate.get_user", return_value=None),
        patch("auth.authenticate_cas.authenticate_cas", return_value=expected) as mock_cas,
    ):
        resp = TestClient(app).post("/token-oidc", json={"id_token": token})
    assert resp.status_code == 200
    assert resp.json()["access_token"] == "provisioned-jwt"
    cas_arg = mock_cas.call_args.args[0]
    assert cas_arg.login == "nouveau"
    assert cas_arg.members == ["cn=enseignants,ou=groups,dc=lnm,dc=fr"]


def test_logout_revokes_oidc_rs256_token(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey],
) -> None:
    from collections.abc import Iterator
    from contextlib import contextmanager

    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import Connection
    from sqlalchemy.pool import StaticPool

    import repositories.revoked_tokens as revoked_repo

    private_key, public_key = rsa_keys
    _configure_oidc(monkeypatch, public_key)

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE LNM_revoked_token ("
                "jti VARCHAR(64) NOT NULL PRIMARY KEY, expires_at DATETIME NOT NULL)"
            )
        )

    @contextmanager
    def _read_conn() -> Iterator[Connection]:
        with engine.connect() as conn:
            yield conn

    @contextmanager
    def _write_conn() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    monkeypatch.setattr(revoked_repo, "get_read_connection", _read_conn)
    monkeypatch.setattr(revoked_repo, "get_connection", _write_conn)

    bearer = _sign_oidc_jwt(private_key, {"jti": "oidc-logout-jti"})
    db_user = _fake_db_user()
    headers = {"Authorization": f"Bearer {bearer}"}
    client = TestClient(app)
    try:
        with patch("api.dependencies.auth_deps.get_user", return_value=db_user):
            assert client.get("/access_auth", headers=headers).status_code == 200
            assert client.post("/logout", headers=headers).status_code == 200
            assert client.get("/access_auth", headers=headers).status_code == 401
    finally:
        engine.dispose()


def test_alg_none_token_rejected_without_jwks_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER", "https://learn.example.org/auth/realms/learnagement")
    monkeypatch.setattr(
        oidc,
        "_jwk_client",
        lambda _url: (_ for _ in ()).throw(AssertionError("JWKS should not be called")),
    )
    unsigned = jwt.encode({"login": "alice", "exp": datetime(2099, 1, 1, tzinfo=UTC)}, "", "none")
    resp = TestClient(app).get("/access_auth", headers={"Authorization": f"Bearer {unsigned}"})
    assert resp.status_code == 401
