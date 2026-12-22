"""Les tableaux de bord refusent de démarrer sans clé de signature : les tests en posent une."""

import os
from collections.abc import Callable

import pytest

os.environ.setdefault("JWT_SIGNING_KEY", "cle-de-test-uniquement-pour-les-tableaux-de-bord")


@pytest.fixture
def sign_in(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Fait d'un appel direct à un callback la requête d'un utilisateur connecté."""
    import identity

    def as_user(role: str = "enseignant", user_id: int = 1) -> None:
        claims = {"id": user_id, "roles": [role]}
        monkeypatch.setattr(identity, "token_from_cookie", lambda: "tok")
        monkeypatch.setattr(identity, "decode_token", lambda _token: claims)

    return as_user
