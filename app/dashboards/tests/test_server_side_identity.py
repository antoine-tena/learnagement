"""Le jeton, l'identifiant et le rôle restent au serveur : le navigateur ne les reçoit pas et ne
peut pas les changer."""

import importlib
import time
from collections.abc import Callable
from types import ModuleType

import jwt
import pandas as pd
import pytest
from flask.testing import FlaskClient

from auth import SECRET_KEY, TOKEN_COOKIE

TEACHER_ID = 7
FORGED_BROWSER_VALUES = {"user_id": 99, "role": "etudiant", "token": "jeton-forge"}


@pytest.fixture(scope="module")
def main_module() -> ModuleType:
    with pytest.MonkeyPatch.context() as env:
        env.setenv("ENV", "dev")
        env.setenv("SESSION_TIMEOUT", "3600")
        return importlib.import_module("main")


def teacher_token() -> str:
    claims = {"id": TEACHER_ID, "roles": ["enseignant"], "exp": int(time.time()) + 600}
    return jwt.encode(claims, SECRET_KEY, algorithm="HS256")


@pytest.fixture
def browser(main_module: ModuleType) -> FlaskClient:
    client = main_module.server.test_client()
    client.set_cookie(TOKEN_COOKIE, teacher_token())
    return client


def callback_with_output(main_module: ModuleType, output: str) -> str:
    (key,) = [key for key in main_module.app.callback_map if output in key.strip(".").split("...")]
    return key


def post_callback(browser: FlaskClient, main_module: ModuleType, output: str, values: dict):
    """La requête d'un navigateur, qui remplit chaque entrée et état comme il l'entend."""
    key = callback_with_output(main_module, output)
    callback = main_module.app.callback_map[key]
    outputs = [
        dict(zip(("id", "property"), part.rsplit(".", 1))) for part in key.strip(".").split("...")
    ]

    def filled(dependencies: list[dict]) -> list[dict]:
        return [{**one, "value": values.get(one["id"])} for one in dependencies]

    body = {
        "output": key,
        "outputs": outputs if key.startswith("..") else outputs[0],
        "inputs": filled(callback["inputs"]),
        "state": filled(callback["state"]),
        "changedPropIds": [],
    }
    return browser.post("/_dash-update-component", json=body)


def test_the_page_response_never_carries_the_token(
    browser: FlaskClient, main_module: ModuleType
) -> None:
    address = {"url": "/enseignant/"}
    response = post_callback(browser, main_module, "page-content.children", address)

    assert response.status_code == 200
    assert teacher_token().split(".")[1][:20] not in response.get_data(as_text=True)
    with browser.session_transaction() as session:
        assert "token" not in session


def test_the_layout_holds_no_identity(browser: FlaskClient) -> None:
    layout = browser.get("/_dash-layout").get_data(as_text=True)

    for store_id in FORGED_BROWSER_VALUES:
        assert f'"id":"{store_id}"' not in layout


def test_no_callback_reads_the_identity_from_the_browser(main_module: ModuleType) -> None:
    read_from_browser = {
        one["id"]
        for callback in main_module.app.callback_map.values()
        for one in [*callback["inputs"], *callback["state"]]
    }

    assert read_from_browser.isdisjoint({*FORGED_BROWSER_VALUES, "status"})


def test_a_role_changed_in_the_browser_changes_nothing(
    browser: FlaskClient, main_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pages.curriculum import modules_data

    asked: list[tuple[str, int]] = []
    modules = pd.DataFrame([{"id_module": 1, "code_module": "INFO1"}])

    def answering_as(role: str) -> Callable[[str, int], pd.DataFrame]:
        def read_modules(_token: str, person: int) -> pd.DataFrame:
            asked.append((role, person))
            return modules

        return read_modules

    monkeypatch.setattr(modules_data, "get_moduleByEnseignantId", answering_as("enseignant"))
    monkeypatch.setattr(modules_data, "get_moduleByEtudiantId", answering_as("etudiant"))

    response = post_callback(
        browser, main_module, "app11_filtre_module.options", FORGED_BROWSER_VALUES
    )

    assert response.status_code == 200
    assert asked == [("enseignant", TEACHER_ID)]
