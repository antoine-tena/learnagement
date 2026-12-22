"""Un processus de l'API à part pour les tests : il répond aux requêtes qu'on lui dicte.

Une ligne reçue (le nom d'une requête de `REQUESTS`), une ligne rendue (le code de la réponse).
"""

import os
import sys
from contextlib import nullcontext

import pytest
from fastapi.testclient import TestClient

from app import app
from auth import authenticate_lnm
from tests import throttle_database

STATUS_PREFIX = "status="
REQUESTS: dict[str, tuple[str, dict[str, dict[str, str]]]] = {
    "login": ("/token", {"data": {"username": "alice.fictive@example.org", "password": "faux"}}),
    "activation": (
        "/account-activation/confirm",
        {"json": {"token": "inconnu", "password": "un-mot-de-passe-solide"}},
    ),
}


def answer_requests() -> None:
    patch = pytest.MonkeyPatch()
    database_url = os.environ[throttle_database.URL_VARIABLE]
    throttle_database.use_engine(patch, throttle_database.engine_for(database_url))
    patch.setattr(authenticate_lnm, "get_user", lambda _login: None)
    patch.setattr("domains.account_activation.routes.get_connection", nullcontext)
    patch.setattr("domains.account_activation.routes.service.activate", lambda *_args: False)
    client = TestClient(app)
    for line in sys.stdin:
        path, body = REQUESTS[line.strip()]
        status_code = client.post(path, **body).status_code
        sys.stdout.write(f"{STATUS_PREFIX}{status_code}\n")
        sys.stdout.flush()


if __name__ == "__main__":
    answer_requests()
