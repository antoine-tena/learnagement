"""Tests unitaires des routes d'import scraping (learnagement#T-49)."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.pool import StaticPool

import domains.import_scraping as import_scraping
from api.dependencies import get_current_active_user
from app import app
from models.user import User

ADMIN_USER = User(
    id=301,
    prenom="David",
    nom="Admin",
    ExplicitSecondaryK="david.admin",
    main_role="administratif",
    roles=["connected_user", "administratif"],
    responsibilities=[],
)

STUDENT_USER = User(
    id=101,
    prenom="Alice",
    nom="Etudiant",
    ExplicitSecondaryK="alice.etudiant",
    main_role="etudiant",
    roles=["connected_user", "etudiant"],
    responsibilities=[],
)

TEACHER_USER = User(
    id=201,
    prenom="Bob",
    nom="Enseignant",
    ExplicitSecondaryK="bob.enseignant",
    main_role="enseignant",
    roles=["connected_user", "enseignant", "responsable_etudes"],
    responsibilities=[],
)

SCHEMA = """
CREATE TABLE MAQUETTE_discipline (id_discipline INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT UNIQUE);
CREATE TABLE LNM_semestre (id_semestre INTEGER PRIMARY KEY, semestre TEXT);
CREATE TABLE LNM_etudiant (id_etudiant INTEGER PRIMARY KEY);
CREATE TABLE LNM_administratif (id_administratif INTEGER PRIMARY KEY);
CREATE TABLE LNM_enseignant (
    id_enseignant INTEGER PRIMARY KEY,
    prenom TEXT, nom TEXT, mail TEXT UNIQUE,
    `service statutaire` INTEGER NOT NULL, decharge INTEGER NOT NULL
);
CREATE VIEW account_id AS
    SELECT id_etudiant AS id, 'LNM_etudiant' AS source_table FROM LNM_etudiant
    UNION ALL
    SELECT id_enseignant AS id, 'LNM_enseignant' AS source_table FROM LNM_enseignant
    UNION ALL
    SELECT id_administratif AS id, 'LNM_administratif' AS source_table FROM LNM_administratif;
INSERT INTO LNM_etudiant (id_etudiant) VALUES (10);
CREATE TABLE MAQUETTE_module (
    id_module INTEGER PRIMARY KEY AUTOINCREMENT,
    code_module TEXT UNIQUE, hCM REAL DEFAULT 0, hTD REAL DEFAULT 0, hTP REAL DEFAULT 0
);
INSERT INTO MAQUETTE_module (code_module, hCM, hTD, hTP) VALUES ('INFO731', 0, 0, 0);
"""


@pytest.fixture(autouse=True)
def _reset_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


@pytest.fixture()
def sqlite_engine(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    raw = engine.raw_connection()
    try:
        raw.executescript(SCHEMA)
        raw.commit()
    finally:
        raw.close()

    @contextmanager
    def _connect() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    monkeypatch.setattr(import_scraping, "get_connection", _connect)
    yield engine
    app.dependency_overrides.clear()
    engine.dispose()


def _client_for(user: User | None) -> TestClient:
    app.dependency_overrides.clear()
    if user is not None:
        app.dependency_overrides[get_current_active_user] = lambda: user
    return TestClient(app)


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/import/scraping/disciplines", {"disciplines": ["Informatique"]}),
        ("/import/scraping/semestres", {"semestres": [{"id_semestre": 5, "semestre": "S5"}]}),
        (
            "/import/scraping/enseignants",
            {"enseignants": [{"prenom": "Alice", "nom": "Dupont", "mail": "alice@example.org"}]},
        ),
        (
            "/import/scraping/modules/heures",
            {"modules": [{"code_module": "INFO731", "h_td": 12.5}]},
        ),
    ],
)
def test_anonymous_is_rejected_with_401(path: str, payload: dict[str, object]) -> None:
    client = _client_for(None)
    response = client.post(path, json=payload)
    assert response.status_code == 401


@pytest.mark.parametrize("user", [STUDENT_USER, TEACHER_USER])
@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/import/scraping/disciplines", {"disciplines": ["Informatique"]}),
        ("/import/scraping/semestres", {"semestres": [{"id_semestre": 5, "semestre": "S5"}]}),
        (
            "/import/scraping/enseignants",
            {"enseignants": [{"prenom": "Alice", "nom": "Dupont", "mail": "alice@example.org"}]},
        ),
        (
            "/import/scraping/modules/heures",
            {"modules": [{"code_module": "INFO731", "h_td": 12.5}]},
        ),
    ],
)
def test_unauthorized_roles_are_rejected_with_403(
    user: User, path: str, payload: dict[str, object]
) -> None:
    client = _client_for(user)
    response = client.post(path, json=payload)
    assert response.status_code == 403


def test_import_disciplines_nominal(sqlite_engine: Engine) -> None:
    client = _client_for(ADMIN_USER)
    response = client.post(
        "/import/scraping/disciplines",
        json={"disciplines": ["  L'informatique  ", "Mathématiques"]},
    )
    assert response.status_code == 200
    assert response.json() == {"imported": 2}
    with sqlite_engine.connect() as conn:
        rows = [row[0] for row in conn.execute(text("SELECT nom FROM MAQUETTE_discipline"))]
    assert rows == ["L'informatique", "Mathématiques"]


def test_import_semesters_nominal(sqlite_engine: Engine) -> None:
    client = _client_for(ADMIN_USER)
    response = client.post(
        "/import/scraping/semestres",
        json={"semestres": [{"id_semestre": 5, "semestre": " S5 "}]},
    )
    assert response.status_code == 200
    assert response.json() == {"imported": 1}
    with sqlite_engine.connect() as conn:
        rows = list(conn.execute(text("SELECT id_semestre, semestre FROM LNM_semestre")))
    assert rows == [(5, "S5")]


def test_import_teachers_nominal(sqlite_engine: Engine) -> None:
    client = _client_for(ADMIN_USER)
    response = client.post(
        "/import/scraping/enseignants",
        json={
            "enseignants": [
                {"prenom": " Alice ", "nom": "DUPONT", "mail": " ALICE@EXAMPLE.ORG "},
            ]
        },
    )
    assert response.status_code == 200
    assert response.json() == {"imported": 1}
    with sqlite_engine.connect() as conn:
        rows = list(
            conn.execute(
                text(
                    "SELECT id_enseignant, prenom, nom, mail, `service statutaire`, decharge "
                    "FROM LNM_enseignant"
                )
            )
        )
    assert rows == [(11, "Alice", "DUPONT", "alice@example.org", 0, 0)]


def test_import_module_hours_nominal(sqlite_engine: Engine) -> None:
    client = _client_for(ADMIN_USER)
    response = client.post(
        "/import/scraping/modules/heures",
        json={"modules": [{"code_module": "INFO731", "h_cm": 10.0, "h_td": 12.5}]},
    )
    assert response.status_code == 200
    assert response.json() == {"imported": 2}
    with sqlite_engine.connect() as conn:
        rows = list(
            conn.execute(
                text("SELECT hCM, hTD, hTP FROM MAQUETTE_module WHERE code_module = 'INFO731'")
            )
        )
    assert rows == [(10.0, 12.5, 0.0)]


def test_validation_rejects_invalid_payloads() -> None:
    client = _client_for(ADMIN_USER)
    assert client.post("/import/scraping/disciplines", json={"disciplines": []}).status_code == 422
    assert (
        client.post("/import/scraping/disciplines", json={"disciplines": ["   "]}).status_code
        == 422
    )
    assert (
        client.post(
            "/import/scraping/semestres",
            json={"semestres": [{"id_semestre": 0, "semestre": "S0"}]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/import/scraping/enseignants",
            json={"enseignants": [{"prenom": "A", "nom": "B", "mail": "pas-un-mail"}]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/import/scraping/modules/heures",
            json={"modules": [{"code_module": "INFO731"}]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/import/scraping/modules/heures",
            json={"modules": [{"code_module": "INFO731", "h_cm": -1.0}]},
        ).status_code
        == 422
    )
