"""Contrôle d'accès des projets : laissez-passer 30 s, forwardAuth, jeton court, Origin."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.pool import StaticPool

from app import app
from core.projects import ProjectManifest
from domains.lnm_etudiant import students_list
from domains.projects.tokens import (
    PROJECT_SESSION_COOKIE,
    create_project_request_token,
    create_project_session_token,
)
from models.request import SQLRequest
from models.user import User, UserInDB

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
SCHEMA = [
    "CREATE TABLE LNM_project_pass ("
    "id_project_pass INTEGER PRIMARY KEY, "
    "token_digest TEXT, project_name TEXT, login TEXT, "
    "expires_at DATETIME, used_at DATETIME)",
]

MES_ABSENCES = ProjectManifest(
    name="mes-absences",
    title="Mes absences",
    roles=["etudiant"],
    api=["GET /etudiants/{id_etudiant}/absences"],
    port=8000,
    test="php tests/run.php",
    owner="antoine",
)
AUTRE_PROJET = ProjectManifest(
    name="autre-projet",
    title="Autre projet",
    roles=["etudiant", "enseignant"],
    api=["GET /etudiants/{id_etudiant}/absences"],
    port=8000,
    test="php tests/run.php",
    owner="antoine",
)
MANIFESTS = {"mes-absences": MES_ABSENCES, "autre-projet": AUTRE_PROJET}

USERS = {
    "etu1": UserInDB(
        id=10,
        login="etu1",
        prenom="Ada",
        nom="Lovelace",
        ExplicitSecondaryK="etu1",
        main_role="etudiant",
        roles=["etudiant"],
    ),
    "ens1": UserInDB(
        id=20,
        login="ens1",
        prenom="Alan",
        nom="Turing",
        ExplicitSecondaryK="ens1",
        main_role="enseignant",
        roles=["enseignant"],
    ),
}


@pytest.fixture
def engine() -> Engine:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as conn:
        for statement in SCHEMA:
            conn.execute(text(statement))
    return engine


@pytest.fixture
def client(engine: Engine) -> Iterator[TestClient]:
    @contextmanager
    def connection() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    def fake_db_request(requester: User, request: SQLRequest) -> list[dict[str, str]]:
        from access_control.checker import check_access

        check_access(request=request, user=requester)
        return [{"code_module": "INFO301", "schedule": "2026-10-01T08:00"}]

    with (
        patch("domains.projects.routes.get_connection", connection),
        patch("domains.projects.routes.datetime") as mock_dt,
        patch("core.projects.load_projects", return_value=MANIFESTS),
        patch("api.dependencies.auth_deps.get_project", side_effect=MANIFESTS.get),
        patch("domains.projects.service.get_project", side_effect=MANIFESTS.get),
        patch("api.dependencies.auth_deps.get_user", side_effect=USERS.get),
        patch("auth.authenticate_tools.is_token_revoked", return_value=False),
        patch("domains.projects.service.get_user", side_effect=USERS.get),
        patch.object(students_list, "db_request", side_effect=fake_db_request),
    ):
        mock_dt.now.return_value = NOW
        yield TestClient(app)


def test_student_reads_own_absences_via_project_token(client: TestClient) -> None:
    token = create_project_request_token("etu1", 10, "mes-absences", ["etudiant"])
    resp = client.get(
        "/etudiants/10/absences",
        headers={"Authorization": f"Bearer {token}", "X-Project-Name": "mes-absences"},
    )
    assert resp.status_code == HTTPStatus.OK
    assert resp.json() == [{"code_module": "INFO301", "schedule": "2026-10-01T08:00"}]


def test_student_cannot_read_other_student_absences(client: TestClient) -> None:
    token = create_project_request_token("etu1", 10, "mes-absences", ["etudiant"])
    resp = client.get(
        "/etudiants/99/absences",
        headers={"Authorization": f"Bearer {token}", "X-Project-Name": "mes-absences"},
    )
    assert resp.status_code == HTTPStatus.FORBIDDEN


def test_project_cannot_call_undeclared_route(client: TestClient) -> None:
    token = create_project_request_token("etu1", 10, "mes-absences", ["etudiant"])
    resp = client.get(
        "/etudiants/absences",
        headers={"Authorization": f"Bearer {token}", "X-Project-Name": "mes-absences"},
    )
    assert resp.status_code == HTTPStatus.FORBIDDEN


def test_teacher_forbidden_on_student_only_project(client: TestClient) -> None:
    token = create_project_request_token("ens1", 20, "mes-absences", ["enseignant"])
    resp = client.get(
        "/etudiants/10/absences",
        headers={"Authorization": f"Bearer {token}", "X-Project-Name": "mes-absences"},
    )
    assert resp.status_code == HTTPStatus.FORBIDDEN


def test_project_token_presented_by_another_project_returns_401(client: TestClient) -> None:
    token = create_project_request_token("etu1", 10, "mes-absences", ["etudiant"])
    resp = client.get(
        "/etudiants/10/absences",
        headers={"Authorization": f"Bearer {token}", "X-Project-Name": "autre-projet"},
    )
    assert resp.status_code == HTTPStatus.UNAUTHORIZED


def test_pass_exchange_and_replay_and_expiry(engine: Engine) -> None:
    @contextmanager
    def connection() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    current_time = NOW

    class FakeDatetime:
        @staticmethod
        def now(_tz: object = None) -> datetime:
            return current_time

    from auth.authenticate_tools import create_access_token

    student_jwt = create_access_token({"login": "etu1"})

    with (
        patch("domains.projects.routes.get_connection", connection),
        patch("domains.projects.routes.datetime", FakeDatetime),
        patch("core.projects.load_projects", return_value=MANIFESTS),
        patch("api.dependencies.auth_deps.get_project", side_effect=MANIFESTS.get),
        patch("domains.projects.service.get_project", side_effect=MANIFESTS.get),
        patch("api.dependencies.auth_deps.get_user", side_effect=USERS.get),
        patch("auth.authenticate_tools.is_token_revoked", return_value=False),
        patch("domains.projects.service.get_user", side_effect=USERS.get),
    ):
        client = TestClient(app)

        # Enseignant refusé sur projet réservé à etudiant
        teacher_jwt = create_access_token({"login": "ens1"})
        r_teacher = client.post(
            "/projects/mes-absences/pass",
            headers={"Authorization": f"Bearer {teacher_jwt}"},
        )
        assert r_teacher.status_code == HTTPStatus.FORBIDDEN

        # Étudiant obtient un laissez-passer 30 s
        r_pass = client.post(
            "/projects/mes-absences/pass",
            headers={"Authorization": f"Bearer {student_jwt}"},
        )
        assert r_pass.status_code == HTTPStatus.OK
        pass_token = r_pass.json()["pass_token"]

        # forwardAuth échange le laissez-passer contre un cookie
        r_auth = client.get(
            "/projects/auth",
            headers={
                "X-Forwarded-Host": "mes-absences.localhost:18443",
                "X-Forwarded-Proto": "https",
                "X-Forwarded-Uri": f"/?onglet=1&pass={pass_token}",
            },
            follow_redirects=False,
        )
        assert r_auth.status_code == HTTPStatus.FOUND
        assert PROJECT_SESSION_COOKIE in r_auth.cookies
        # Absolue : Traefik résout une adresse relative contre celle de l'API
        assert r_auth.headers["location"] == "https://mes-absences.localhost:18443/?onglet=1"

        # Rejouer le laissez-passer -> 401
        r_replay = client.get(
            "/projects/auth",
            headers={
                "X-Forwarded-Host": "mes-absences.localhost",
                "X-Forwarded-Uri": f"/?pass={pass_token}",
            },
            follow_redirects=False,
        )
        assert r_replay.status_code == HTTPStatus.UNAUTHORIZED

        # Cookie d'un projet présenté sur un autre projet -> 401
        other_cookie = create_project_session_token("etu1", "autre-projet")
        r_cross = client.get(
            "/projects/auth",
            headers={"X-Forwarded-Host": "mes-absences.localhost", "X-Forwarded-Uri": "/"},
            cookies={PROJECT_SESSION_COOKIE: other_cookie},
        )
        assert r_cross.status_code == HTTPStatus.UNAUTHORIZED

        # Laissez-passer expiré après 31 s -> 401
        r_pass2 = client.post(
            "/projects/mes-absences/pass",
            headers={"Authorization": f"Bearer {student_jwt}"},
        )
        pass_token2 = r_pass2.json()["pass_token"]
        current_time = NOW + timedelta(seconds=31)
        r_expired = client.get(
            "/projects/auth",
            headers={
                "X-Forwarded-Host": "mes-absences.localhost",
                "X-Forwarded-Uri": f"/?pass={pass_token2}",
            },
            follow_redirects=False,
        )
        assert r_expired.status_code == HTTPStatus.UNAUTHORIZED


def test_write_from_project_origin_is_refused(client: TestClient) -> None:
    resp = client.post(
        "/projects/mes-absences/pass",
        headers={"Origin": "http://mes-absences.localhost"},
    )
    assert resp.status_code == HTTPStatus.FORBIDDEN
