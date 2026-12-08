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
