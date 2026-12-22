"""Les personnes fictives des tests de notes, et un client de l'API connecté en leur nom."""

import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_current_active_user
from app import app
from models.user import User


def _user(identifier: int, role: str, *extra_roles: str) -> User:
    return User(
        id=identifier,
        prenom="Ada",
        nom="Fictive",
        ExplicitSecondaryK="ada.fictive",
        main_role=role,
        roles=["connected_user", role, *extra_roles],
        responsibilities=[],
    )


ALICE = _user(101, "etudiant")
RESPONSIBLE = _user(7, "enseignant")
OTHER_TEACHER = _user(8, "enseignant")
STAFF = _user(1, "administratif")


def client_of(monkeypatch: pytest.MonkeyPatch, user: User) -> TestClient:
    monkeypatch.setitem(app.dependency_overrides, get_current_active_user, lambda: user)
    return TestClient(app)
