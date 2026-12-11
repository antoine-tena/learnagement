"""GET /etudiants/absences : le filtre d'un enseignant ne lui ouvre que son périmètre."""

import pytest
from fastapi import HTTPException

from access_control.checker import check_access
from domains.lnm_etudiant import students_list
from models.request import SQLRequest
from models.user import User

FORBIDDEN = 403
SELF = 1
OTHER = 2


def user(main_role: str, *extra_roles: str) -> User:
    return User(
        id=SELF,
        prenom="Ada",
        nom="Test",
        ExplicitSecondaryK="ada",
        main_role=main_role,
        roles=[main_role, *extra_roles],
    )


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[SQLRequest]:
    allowed_requests: list[SQLRequest] = []

    def check_then_record(requester: User, request: SQLRequest) -> list[dict[str, object]]:
        check_access(request=request, user=requester)
        allowed_requests.append(request)
        return []

    monkeypatch.setattr(students_list, "db_request", check_then_record)
    return allowed_requests


def absences(requester: User, **filters: int) -> None:
    students_list.get_etudiants_absences(requester, students_list.AbsencesFilters(**filters))


@pytest.mark.parametrize(
    ("filter_name", "column"),
    [
        ("id_enseignant", "CLASS_session.id_enseignant"),
        ("id_responsable", "MAQUETTE_module.id_responsable"),
    ],
)
def test_a_teacher_reads_the_absences_of_their_own_scope(
    sent: list[SQLRequest], filter_name: str, column: str
) -> None:
    absences(user("enseignant"), **{filter_name: SELF})

    assert f"{column} = %({filter_name})s" in sent[0].request
    assert sent[0].params == {filter_name: SELF}


@pytest.mark.parametrize(
    ("main_role", "filters"),
    [
        ("enseignant", {"id_enseignant": OTHER}),
        ("enseignant", {"id_responsable": OTHER}),
        ("enseignant", {}),
        ("etudiant", {}),
        ("etudiant", {"id_enseignant": SELF}),
    ],
)
def test_nothing_outside_that_scope(
    sent: list[SQLRequest], main_role: str, filters: dict[str, int]
) -> None:
    with pytest.raises(HTTPException) as refusal:
        absences(user(main_role), **filters)

    assert refusal.value.status_code == FORBIDDEN
    assert not sent


def test_the_studies_manager_reads_all_absences(sent: list[SQLRequest]) -> None:
    absences(user("administratif", "responsable_etudes"))

    assert "WHERE" not in sent[0].request
