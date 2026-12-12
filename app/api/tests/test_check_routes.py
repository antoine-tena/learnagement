"""La comparaison maquette / séquençage ne garde rien de l'appel précédent."""

import pytest
from fastapi import HTTPException

from access_control.checker import check_access
from models.request import SQLRequest
from models.user import User
from system import check

FORBIDDEN = 403


def teacher(teacher_id: int) -> User:
    return User(
        id=teacher_id,
        prenom="Ada",
        nom="Test",
        ExplicitSecondaryK=f"teacher-{teacher_id}",
        main_role="enseignant",
        roles=["enseignant", f"teacher-{teacher_id}"],
    )


STUDIES_MANAGER = User(
    id=9,
    prenom="Grace",
    nom="Test",
    ExplicitSecondaryK="manager",
    main_role="administratif",
    roles=["administratif", "responsable_etudes"],
)


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[SQLRequest]:
    """Les requêtes qui passent le contrôle des droits, sans base."""
    allowed_requests: list[SQLRequest] = []

    def check_then_record(user: User, request: SQLRequest) -> list:
        check_access(request=request, user=user)
        allowed_requests.append(request)
        return []

    monkeypatch.setattr(check, "db_request", check_then_record)
    return allowed_requests


def test_the_teacher_comparison_forgets_the_previous_call(sent: list[SQLRequest]) -> None:
    check.maquette_vs_sequencage_by_idResp(1, teacher(1))
    check.maquette_vs_sequencage_by_idResp(2, teacher(2))

    assert [request.params for request in sent] == [{"id_responsable": 1}, {"id_responsable": 2}]


def test_a_teacher_cannot_read_the_comparison_of_another(sent: list[SQLRequest]) -> None:
    check.maquette_vs_sequencage_by_idResp(1, STUDIES_MANAGER)

    with pytest.raises(HTTPException) as refusal:
        check.maquette_vs_sequencage_by_idResp(1, teacher(2))

    assert refusal.value.status_code == FORBIDDEN
