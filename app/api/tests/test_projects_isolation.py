"""Ce qu'un projet ne peut pas faire : la session à la place du jeton, le jeton d'un autre."""

from collections.abc import Iterator
from contextlib import contextmanager
from http import HTTPStatus
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine

from app import app
from core.projects import ProjectManifest
from domains.lnm_etudiant import students_list
from domains.projects.tokens import (
    PROJECT_SESSION_COOKIE,
    create_project_request_token,
    create_project_session_token,
)
from models.user import UserInDB

OWN_ADDRESS = "10.89.1.2"
OTHER_ADDRESS = "10.89.2.2"
ADDRESS_BY_HOST = {"container-mes-absences": OWN_ADDRESS}
MES_ABSENCES = ProjectManifest(
    name="mes-absences",
    title="Mes absences",
    roles=["etudiant"],
    api=["GET /etudiants/{id_etudiant}/absences"],
    host="container-mes-absences",
)
STUDENT = UserInDB(
    id=10,
    login="etu1",
    prenom="Ada",
    nom="Lovelace",
    ExplicitSecondaryK="etu1",
    main_role="etudiant",
    roles=["etudiant"],
)


def _resolve(host: str, *_args: object, **_options: object) -> list[tuple[object, ...]]:
    return [(None, None, None, "", (ADDRESS_BY_HOST[host], 0))]


@pytest.fixture(autouse=True)
def project_instance() -> Iterator[None]:
    engine = create_engine("sqlite://")

    @contextmanager
    def connection() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    with (
        patch("domains.projects.routes.get_connection", connection),
        patch("api.dependencies.auth_deps.get_project", return_value=MES_ABSENCES),
        patch("domains.projects.service.get_project", return_value=MES_ABSENCES),
        patch("api.dependencies.auth_deps.get_user", return_value=STUDENT),
        patch("domains.projects.service.get_user", return_value=STUDENT),
        patch("auth.authenticate_tools.is_token_revoked", return_value=False),
        patch.object(students_list, "db_request", return_value=[]),
        patch("socket.getaddrinfo", side_effect=_resolve),
    ):
        yield


def _absences(address: str, token: str, headers: dict[str, str] | None = None) -> int:
    client = TestClient(app, client=(address, 50000))
    authorization = {"Authorization": f"Bearer {token}"}
    return client.get("/etudiants/10/absences", headers=authorization | (headers or {})).status_code


def test_project_session_cookie_is_not_an_api_token() -> None:
    session = create_project_session_token("etu1", "mes-absences")

    assert _absences(OWN_ADDRESS, session) == HTTPStatus.UNAUTHORIZED


def test_project_token_works_from_its_own_container() -> None:
    token = create_project_request_token("etu1", 10, "mes-absences", ["etudiant"])

    assert _absences(OWN_ADDRESS, token) == HTTPStatus.OK


@pytest.mark.parametrize("headers", [{}, {"X-Project-Name": "mes-absences"}])
def test_project_token_from_another_container_returns_401(headers: dict[str, str]) -> None:
    token = create_project_request_token("etu1", 10, "mes-absences", ["etudiant"])

    assert _absences(OTHER_ADDRESS, token, headers) == HTTPStatus.UNAUTHORIZED


def test_forward_auth_hides_the_project_session_from_the_project() -> None:
    session = create_project_session_token("etu1", "mes-absences")
    client = TestClient(app)

    response = client.get(
        "/projects/auth",
        headers={
            "X-Forwarded-Host": "mes-absences.localhost",
            "X-Forwarded-Uri": "/",
            "Cookie": f"theme=dark; {PROJECT_SESSION_COOKIE}={session}",
        },
    )

    assert response.status_code == HTTPStatus.OK
    assert response.headers["cookie"] == "theme=dark"
