"""La carte des stages : des villes et des nombres, chacun dans les filières qu'il suit."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.pool import StaticPool

from api.dependencies import get_current_active_user
from app import app
from models.user import User

SCHEMA = (
    "CREATE TABLE LNM_filiere (id_filiere INTEGER PRIMARY KEY, nom_filiere TEXT)",
    "CREATE TABLE LNM_promo (id_promo INTEGER PRIMARY KEY, id_filiere INTEGER, annee INTEGER)",
    "CREATE TABLE LNM_etudiant (id_etudiant INTEGER PRIMARY KEY, nom TEXT, id_promo INTEGER)",
    "CREATE TABLE LNM_stage (id_stage INTEGER PRIMARY KEY, id_etudiant INTEGER, ville TEXT,"
    " pays TEXT, adresse TEXT)",
    "CREATE TABLE LNM_city (name TEXT, country TEXT, latitude REAL, longitude REAL)",
    "INSERT INTO LNM_filiere VALUES (1, 'IDU'), (2, 'SEA')",
    "INSERT INTO LNM_promo VALUES (13, 1, 3), (14, 1, 4), (24, 2, 4)",
    "INSERT INTO LNM_etudiant VALUES (1, 'A', 13), (2, 'B', 14), (3, 'C', 24), (4, 'D', 14)",
    "INSERT INTO LNM_city VALUES ('Annecy', 'France', 45.8992, 6.1294),"
    " ('Genève', 'Suisse', 46.2044, 6.1432)",
    "INSERT INTO LNM_stage VALUES"
    " (1, 1, 'Annecy', 'France', '1 rue Imaginaire'),"
    " (2, 2, ' annecy ', NULL, NULL),"
    " (3, 3, 'Annecy', '', NULL),"
    " (4, 4, 'Genève', 'Suisse', NULL),"
    " (5, 4, 'Ville-Fictive', 'France', NULL)",
)
ANNECY = {"city": "Annecy", "country": "France", "latitude": 45.8992, "longitude": 6.1294}


def user(main_role: str, *roles: str, responsibilities: list[dict[str, Any]] | None = None) -> User:
    return User(
        id=9,
        prenom="Ada",
        nom="Fictive",
        ExplicitSecondaryK="ada.fictive",
        main_role=main_role,
        roles=["connected_user", main_role, *roles],
        responsibilities=responsibilities or [],
    )


def internship_manager(**scope: str) -> User:
    return user("enseignant", responsibilities=[{"type_objet": "stage", "dimensions": scope}])


@pytest.fixture(autouse=True)
def database(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as connection:
        for statement in SCHEMA:
            connection.execute(text(statement))

    @contextmanager
    def transaction() -> Iterator[Connection]:
        with engine.begin() as connection:
            yield connection

    monkeypatch.setattr("api.dependencies.get_connection", transaction)
    yield
    engine.dispose()


def get_locations(
    monkeypatch: pytest.MonkeyPatch, requester: User
) -> tuple[int, list[dict[str, Any]]]:
    monkeypatch.setitem(app.dependency_overrides, get_current_active_user, lambda: requester)
    response = TestClient(app).get("/etudiants/stages/locations")
    return response.status_code, response.json() if response.status_code == 200 else []


def counts(rows: list[dict[str, Any]]) -> list[tuple[str, str, int, int]]:
    return [(r["city"], r["program"], r["year"], r["internship_count"]) for r in rows]


@pytest.mark.parametrize("role", ["responsable_etudes", "responsable_stages"])
def test_global_managers_count_every_program_by_city(
    monkeypatch: pytest.MonkeyPatch, role: str
) -> None:
    status, rows = get_locations(monkeypatch, user("administratif", role))

    assert status == 200
    assert counts(rows) == [
        ("Annecy", "IDU", 3, 1),
        ("Annecy", "IDU", 4, 1),
        ("Annecy", "SEA", 4, 1),
        ("Ville-Fictive", "IDU", 4, 1),
        ("Genève", "IDU", 4, 1),
    ]


def test_a_city_is_located_and_an_unknown_one_has_no_coordinates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, rows = get_locations(monkeypatch, user("enseignant", "responsable_etudes"))

    located = {key: rows[0][key] for key in ANNECY}
    unknown = next(r for r in rows if r["city"] == "Ville-Fictive")
    assert located == ANNECY
    assert (unknown["latitude"], unknown["longitude"]) == (None, None)


def test_the_answer_names_no_student_and_no_address(monkeypatch: pytest.MonkeyPatch) -> None:
    _, rows = get_locations(monkeypatch, user("enseignant", "responsable_etudes"))

    assert set(rows[0]) == {*ANNECY, "program", "year", "internship_count"}


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ({"filiere": "SEA"}, [("Annecy", "SEA", 4, 1)]),
        ({"filiere": "IDU", "annee": "3"}, [("Annecy", "IDU", 3, 1)]),
        (
            {"annee": "4", "filiere": "IDU"},
            [
                ("Annecy", "IDU", 4, 1),
                ("Ville-Fictive", "IDU", 4, 1),
                ("Genève", "IDU", 4, 1),
            ],
        ),
    ],
)
def test_a_teacher_only_counts_the_programs_of_their_responsibility(
    monkeypatch: pytest.MonkeyPatch, scope: dict[str, str], expected: list[tuple[Any, ...]]
) -> None:
    status, rows = get_locations(monkeypatch, internship_manager(**scope))

    assert status == 200
    assert counts(rows) == expected


@pytest.mark.parametrize(
    "requester",
    [
        user("etudiant"),
        user("enseignant"),
        user("administratif"),
        user("enseignant", responsibilities=[{"type_objet": "module", "dimensions": {}}]),
    ],
)
def test_the_map_is_refused_without_an_internship_right(
    monkeypatch: pytest.MonkeyPatch, requester: User
) -> None:
    assert get_locations(monkeypatch, requester)[0] == 403
