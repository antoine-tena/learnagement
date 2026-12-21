"""Ce qu'un projet ne peut pas faire : la session à la place du jeton, le jeton d'un autre."""

from collections.abc import Iterator
from contextlib import contextmanager
from http import HTTPStatus
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.pool import StaticPool

from app import app
from auth.authenticate_tools import create_access_token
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
# L'identifiant de connexion n'est pas la clé secondaire : seul le premier retrouve le compte
STUDENT = UserInDB(
    id=10,
    login="ada@example.org",
    prenom="Ada",
    nom="Lovelace",
    ExplicitSecondaryK="Lovelace Ada",
    main_role="etudiant",
    roles=["etudiant"],
)


PASS_TABLE = (
    "CREATE TABLE LNM_project_pass (id_project_pass INTEGER PRIMARY KEY, token_digest TEXT, "
    "project_name TEXT, login TEXT, expires_at DATETIME, used_at DATETIME)"
)


def _find_user(login: str) -> UserInDB | None:
    return STUDENT if login == STUDENT.login else None


def _resolve(host: str, *_args: object, **_options: object) -> list[tuple[object, ...]]:
    return [(None, None, None, "", (ADDRESS_BY_HOST[host], 0))]


@pytest.fixture(autouse=True)
def project_instance() -> Iterator[None]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as conn:
        conn.execute(text(PASS_TABLE))

    @contextmanager
    def connection() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    with (
        patch("domains.projects.routes.get_connection", connection),
        patch("api.dependencies.auth_deps.get_project", return_value=MES_ABSENCES),
        patch("domains.projects.service.get_project", return_value=MES_ABSENCES),
        patch("api.dependencies.auth_deps.get_user", side_effect=_find_user),
        patch("domains.projects.service.get_user", side_effect=_find_user),
        patch("auth.authenticate_tools.is_token_revoked", return_value=False),
        patch.object(students_list, "db_request", return_value=[]),
        patch("socket.getaddrinfo", side_effect=_resolve),
    ):
        yield


def _absences(address: str, token: str, headers: dict[str, str] | None = None) -> int:
    client = TestClient(app, client=(address, 50000))
    authorization = {"Authorization": f"Bearer {token}"}
    answer = client.get("/etudiants/10/absences", headers=authorization | (headers or {}))
    return int(answer.status_code)


def test_project_session_cookie_is_not_an_api_token() -> None:
    session = create_project_session_token(STUDENT.login, "mes-absences")

    assert _absences(OWN_ADDRESS, session) == HTTPStatus.UNAUTHORIZED


def test_project_token_works_from_its_own_container() -> None:
    token = create_project_request_token(STUDENT.login, 10, "mes-absences", ["etudiant"])

    assert _absences(OWN_ADDRESS, token) == HTTPStatus.OK


@pytest.mark.parametrize("headers", [{}, {"X-Project-Name": "mes-absences"}])
def test_project_token_from_another_container_returns_401(headers: dict[str, str]) -> None:
    token = create_project_request_token(STUDENT.login, 10, "mes-absences", ["etudiant"])

    assert _absences(OTHER_ADDRESS, token, headers) == HTTPStatus.UNAUTHORIZED


def test_forward_auth_hides_the_project_session_from_the_project() -> None:
    session = create_project_session_token(STUDENT.login, "mes-absences")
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


def test_pass_opens_the_project_of_an_account_whose_login_is_not_its_key() -> None:
    client = TestClient(app, client=(OWN_ADDRESS, 50000), follow_redirects=False)
    session = {"Authorization": f"Bearer {create_access_token({'login': STUDENT.login})}"}
    pass_token = client.post("/projects/mes-absences/pass", headers=session).json()["pass_token"]
    project = {"X-Forwarded-Host": "mes-absences.localhost"}

    opened = client.get(
        "/projects/auth", headers=project | {"X-Forwarded-Uri": f"/?pass={pass_token}"}
    )
    cookie = opened.cookies[PROJECT_SESSION_COOKIE]
    allowed = client.get(
        "/projects/auth",
        headers=project | {"X-Forwarded-Uri": "/", "Cookie": f"{PROJECT_SESSION_COOKIE}={cookie}"},
    )

    assert opened.status_code == HTTPStatus.FOUND
    assert _absences(OWN_ADDRESS, allowed.headers["X-Project-Token"]) == HTTPStatus.OK
