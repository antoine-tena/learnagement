"""Un stage refusé par la clé (étudiant, date de début) rend 409 avec un message lisible."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.pool import StaticPool

from api.dependencies import get_current_active_user
from app import app
from models.user import User

STUDY_MANAGER = User(
    id=1,
    prenom="Ada",
    nom="Fictive",
    ExplicitSecondaryK="ada.fictive",
    main_role="enseignant",
    roles=["connected_user", "enseignant", "responsable_etudes"],
    responsibilities=[],
)
INTERNSHIP = {
    "entreprise": "Entreprise Fictive",
    "intitule": "Développeur web",
    "description": "d",
    "ville": "Annecy",
    "pays": "France",
    "date_debut": "2027-04-05",
    "date_fin": "2027-08-31",
    "nature": "n",
}
SCHEMA = """
CREATE TABLE LNM_stage (
    id_stage INTEGER PRIMARY KEY, entreprise TEXT, intitule TEXT, description TEXT, ville TEXT,
    pays TEXT, date_debut TEXT, date_fin TEXT, nature TEXT NOT NULL, id_etudiant INTEGER NOT NULL,
    id_enseignant INTEGER, UNIQUE (id_etudiant, date_debut))
"""


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> Iterator[Connection]:
    """La base des stages en mémoire, derrière le vrai `db_request`."""
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.connect() as connection:
        connection.execute(text(SCHEMA))
        connection.commit()

        @contextmanager
        def transaction() -> Iterator[Connection]:
            with connection.begin():
                yield connection

        monkeypatch.setattr("api.dependencies.get_connection", transaction)
        monkeypatch.setitem(
            app.dependency_overrides, get_current_active_user, lambda: STUDY_MANAGER
        )
        yield connection
    engine.dispose()


def post(id_student: int, **changes: str) -> tuple[int, object]:
    client = TestClient(app, raise_server_exceptions=False)
    response = client.post(f"/etudiants/{id_student}/stage", json=INTERNSHIP | changes)
    return response.status_code, response.json()


def count(stored: Connection) -> int:
    with stored.begin():
        return int(stored.execute(text("SELECT COUNT(*) FROM LNM_stage")).scalar_one())


def test_two_students_record_the_same_internship(stored: Connection) -> None:
    assert post(101)[0] == 200
    assert post(102)[0] == 200
    assert count(stored) == 2


def test_the_same_start_date_twice_is_a_readable_conflict(stored: Connection) -> None:
    assert post(101)[0] == 200

    status, body = post(101, intitule="Autre intitulé")

    assert status == 409
    assert body == {"detail": "Cet étudiant a déjà un stage qui commence à cette date."}
    assert count(stored) == 1


def test_another_refusal_of_the_database_is_not_a_conflict(stored: Connection) -> None:
    status, _ = post(101, nature=None)  # type: ignore[arg-type]

    assert status == 500
    assert count(stored) == 0


def test_the_country_is_kept(stored: Connection) -> None:
    assert post(101, pays="Suisse")[0] == 200

    with stored.begin():
        assert stored.execute(text("SELECT pays FROM LNM_stage")).scalar_one() == "Suisse"
