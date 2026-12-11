"""Les routes de contrôle trouvent leur requête et n'y gardent rien de l'appel précédent."""

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute

from access_control.checker import check_access
from models.request import SQLRequest
from models.user import User
from system.check import routes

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

    def check_then_record(user: User, request: SQLRequest) -> list[dict[str, object]]:
        check_access(request=request, user=user)
        allowed_requests.append(request)
        return []

    monkeypatch.setattr(routes, "db_request", check_then_record)
    return allowed_requests


@pytest.mark.parametrize("route", routes.router.routes, ids=lambda route: route.path)
def test_each_check_route_finds_its_query(route: APIRoute, sent: list[SQLRequest]) -> None:
    path_values = dict.fromkeys(route.param_convertors, 1)

    route.endpoint(current_user=STUDIES_MANAGER, **path_values)

    assert len(sent) == 1


def test_the_teacher_comparison_forgets_the_previous_call(sent: list[SQLRequest]) -> None:
    routes.maquette_vs_sequencage_by_id_resp(1, teacher(1))
    routes.maquette_vs_sequencage_by_id_resp(2, teacher(2))

    assert [request.params for request in sent] == [{"id_responsable": 1}, {"id_responsable": 2}]


def test_a_teacher_cannot_read_the_comparison_of_another(sent: list[SQLRequest]) -> None:
    routes.maquette_vs_sequencage_by_id_resp(1, STUDIES_MANAGER)

    with pytest.raises(HTTPException) as refusal:
        routes.maquette_vs_sequencage_by_id_resp(1, teacher(2))

    assert refusal.value.status_code == FORBIDDEN
