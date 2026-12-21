"""Le quota d'un étudiant dit sa filière : il n'est lu que par lui et les relations
internationales."""

from pathlib import Path

import pytest

from models.user import User
from tests.mobility_helpers import (
    RI_USER,
    client_as,
    load_mobility_database,
    run_script,
    student_user,
)

QUOTA_URL = "/university/etudiant/{}/quota"
SCHOOL_YEAR = {"annee_scolaire": "2026-2027"}
# L'étudiant 4 est de la filière 2 : une place de départ au S8, aucune au S9.
STUDENT_QUOTA = {"S8": 1, "S9": 0, "filiere": "SEA"}

_PROGRAMS = """
CREATE TABLE LNM_filiere (id_filiere INTEGER PRIMARY KEY, nom_filiere TEXT);
INSERT INTO LNM_filiere VALUES (1, 'IDU'), (2, 'SEA')
"""


def _staff_user(main_role: str) -> User:
    return User(
        id=901,
        prenom="Sam",
        nom="Fictif",
        ExplicitSecondaryK="sam.fictif",
        main_role=main_role,
        roles=["connected_user", main_role],
        responsibilities=[],
    )


@pytest.fixture(autouse=True)
def _database(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    run_script(load_mobility_database(monkeypatch, tmp_path), _PROGRAMS)


@pytest.mark.parametrize("reader", [student_user(4), RI_USER], ids=["soi-meme", "ri"])
def test_the_student_and_international_office_read_the_quota(
    monkeypatch: pytest.MonkeyPatch, reader: User
) -> None:
    response = client_as(monkeypatch, reader).get(QUOTA_URL.format(4), params=SCHOOL_YEAR)

    assert (response.status_code, response.json()) == (200, STUDENT_QUOTA)


@pytest.mark.parametrize(
    "reader",
    [student_user(1), _staff_user("enseignant"), _staff_user("administratif")],
    ids=["autre-etudiant", "enseignant", "administratif"],
)
def test_nobody_else_learns_the_program_of_a_student(
    monkeypatch: pytest.MonkeyPatch, reader: User
) -> None:
    response = client_as(monkeypatch, reader).get(QUOTA_URL.format(4), params=SCHOOL_YEAR)

    assert response.status_code == 403
    assert "SEA" not in response.text
