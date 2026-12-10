"""Tests de révocation des jetons JWT à la déconnexion (learnagement#T-68)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.pool import StaticPool

import repositories.revoked_tokens as revoked_repo
from app import app
from auth.authenticate_lnm import password_hash
from auth.authenticate_tools import create_access_token
from models.user import UserInDB


@pytest.fixture
def revocation_db(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE LNM_revoked_token (
                    jti VARCHAR(64) NOT NULL PRIMARY KEY,
                    expires_at DATETIME NOT NULL
                )
                """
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
    yield
    engine.dispose()


def _fake_user() -> UserInDB:
    return UserInDB(
        id=42,
        login="prof.demo",
        prenom="Prof",
        nom="Démo",
        mail="prof.demo@example.org",
        ExplicitSecondaryK="prof.demo",
        main_role="enseignant",
        roles=["connected_user", "enseignant"],
        responsibilities=[],
        password2update=False,
        password=password_hash.hash("secret123"),
    )


def test_logout_revokes_jwt_until_expiration(revocation_db: None) -> None:
    user = _fake_user()
    client = TestClient(app)

    with (
        patch("auth.authenticate_lnm.get_user", return_value=user),
        patch("api.dependencies.auth_deps.get_user", return_value=user),
    ):
        login_resp = client.post(
            "/token",
            data={"username": "prof.demo", "password": "secret123", "grant_type": "password"},
        )
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]
        decoded = jwt.decode(token, options={"verify_signature": False})
        assert "jti" in decoded

        # Avant déconnexion : route protégée accessible
        me_before = client.get("/access_auth", headers={"Authorization": f"Bearer {token}"})
        assert me_before.status_code == 200

        # Déconnexion : révoque le jti en base
        logout_resp = client.post("/logout", headers={"Authorization": f"Bearer {token}"})
        assert logout_resp.status_code == 200
        assert logout_resp.json() == {"message": "Logged out"}

        # Après déconnexion : le même jeton est refusé en 401
        me_after = client.get("/access_auth", headers={"Authorization": f"Bearer {token}"})
        assert me_after.status_code == 401


def test_expired_revoked_tokens_are_purged(revocation_db: None) -> None:
    past = datetime.now(UTC) - timedelta(minutes=5)
    revoked_repo.revoke_token("old-jti", past)
    assert not revoked_repo.is_token_revoked("old-jti")

    future = datetime.now(UTC) + timedelta(minutes=10)
    revoked_repo.revoke_token("active-jti", future)
    assert revoked_repo.is_token_revoked("active-jti")


def test_create_access_token_always_includes_unique_jti() -> None:
    t1 = create_access_token({"id": 1, "login": "a"})
    t2 = create_access_token({"id": 1, "login": "a"})
    p1 = jwt.decode(t1, options={"verify_signature": False})
    p2 = jwt.decode(t2, options={"verify_signature": False})
    assert p1["jti"] != p2["jti"]
