"""Tests de non-régression pour le SQL paramétré [ORM] et les routes découpées (T-49)."""

import asyncio
import io
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import openpyxl  # type: ignore[import-untyped]
import pytest
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from domains import apc_kpi_competence, lnm_calendar, lnm_university
from domains.lnm_mobility_assignment import queries as mobility_queries
from domains.lnm_university import (
    campaign,
    exports_diagnostics,
    exports_places,
    exports_wishes,
    wishes_manage,
)
from domains.lnm_university.schemas import CampaignLaunchRequestPayload, DoublantScore
from models.request import SQLRequest
from models.user import User


def _make_user(
    user_id: int = 10,
    main_role: str = "etudiant",
    roles: list[str] | None = None,
) -> User:
    return User(
        id=user_id,
        login="u_test",
        nom="Nom",
        prenom="Prenom",
        mail="u@test.fr",
        main_role=main_role,
        roles=roles or ["connected_user", main_role],
        ExplicitSecondaryK="SEC_K",
    )


def test_calendar_uses_static_parameterized_sql_per_role(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[SQLRequest] = []

    def fake_db(user: User, req: SQLRequest) -> list[dict[str, Any]]:
        captured.append(req)
        return []

    monkeypatch.setattr(lnm_calendar, "db_request", fake_db)
    payload = lnm_calendar.CalendarUpdate(
        url="https://ade-usmb-ro.grenet.fr/ical", url_name="Cours"
    )

    for role, expected_col in (
        ("etudiant", "id_etudiant"),
        ("enseignant", "id_enseignant"),
        ("administratif", "id_administratif"),
    ):
        user = _make_user(user_id=7, main_role=role)
        lnm_calendar.get_user_calendar_urls(7, user)
        lnm_calendar.add_user_calendar_url(7, payload, user)
        lnm_calendar.update_user_calendar_url(7, 99, payload, user)

        select_req, insert_req, update_req = captured[-3:]
        assert f"WHERE {expected_col} = :user_id" in select_req.request
        assert select_req.params == {"user_id": 7}
        assert f"(url_name, {expected_col}, url)" in insert_req.request
        assert insert_req.params == {
            "url_name": "Cours",
            "user_id": 7,
            "url": "https://ade-usmb-ro.grenet.fr/ical",
        }
        assert f"AND {expected_col} = :user_id" in update_req.request
        assert update_req.params is not None
        assert update_req.params["id_calendar"] == 99


def test_calendar_rejects_unknown_or_injected_role(monkeypatch: pytest.MonkeyPatch) -> None:
    called = False

    def fake_db(user: User, req: SQLRequest) -> list[dict[str, Any]]:
        nonlocal called
        called = True
        return []

    monkeypatch.setattr(lnm_calendar, "db_request", fake_db)
    malicious_user = _make_user(main_role="etudiant; DROP TABLE LNM_calendar--")

    with pytest.raises(HTTPException) as exc_info:
        lnm_calendar.get_user_calendar_urls(1, malicious_user)
    assert exc_info.value.status_code == 403
    assert not called


def test_get_metier_ac_binds_id_metier_parameter(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[SQLRequest] = []

    def fake_db(user: User, req: SQLRequest) -> list[dict[str, Any]]:
        captured.append(req)
        return [{"id_situation_professionnelle": 42}]

    monkeypatch.setattr(apc_kpi_competence, "db_request", fake_db)
    user = _make_user()
    rows = apc_kpi_competence.get_metier_ac(42, user)

    assert rows == [{"id_situation_professionnelle": 42}]
    assert len(captured) == 1
    assert ":id_metier" in captured[0].request
    assert "42" not in captured[0].request
    assert captured[0].params == {"id_metier": 42}


def test_save_assignments_uses_static_parameterized_insert(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[SQLRequest] = []

    @contextmanager
    def fake_conn() -> Iterator[object]:
        yield object()

    def fake_db(user: User, req: SQLRequest, conn: object | None = None) -> list[dict[str, Any]]:
        captured.append(req)
        return []

    monkeypatch.setattr(mobility_queries, "get_connection", fake_conn)
    monkeypatch.setattr(mobility_queries, "db_request", fake_db)
    user = _make_user(main_role="administratif", roles=["relations_internationales"])

    mobility_queries.save_assignments(
        [
            {"id_etudiant": 1, "id_partner_university": 10, "id_semestre": 8},
            {
                "id_etudiant": 2,
                "id_partner_university": 20,
                "id_semestre": 9,
                "status": "accepted",
            },
        ],
        {},
        user,
    )

    assert len(captured) == 3
    assert "DELETE FROM MOB_assignment" in captured[0].request
    for insert_req, expected_id in zip(captured[1:], (1, 2), strict=True):
        assert "VALUES (:id_etudiant, :id_partner_university, :id_semestre, :status)" in (
            insert_req.request
        )
        assert insert_req.params is not None
        assert insert_req.params["id_etudiant"] == expected_id


def test_launch_mobility_campaign_computes_z_scores_without_sql_interpolation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[SQLRequest] = []

    @contextmanager
    def fake_conn() -> Iterator[object]:
        yield object()

    def fake_db(user: User, req: SQLRequest, conn: object | None = None) -> list[dict[str, Any]]:
        captured.append(req)
        if "SELECT e.id_etudiant, e.mobility_note, p.id_filiere" in req.request:
            return [
                {"id_etudiant": 1, "mobility_note": 10.0, "id_filiere": 1},
                {"id_etudiant": 2, "mobility_note": 14.0, "id_filiere": 1},
                {"id_etudiant": 99, "mobility_note": 18.0, "id_filiere": 1},
            ]
        return []

    monkeypatch.setattr(campaign, "get_connection", fake_conn)
    monkeypatch.setattr(lnm_university, "db_request", fake_db)
    user = _make_user(main_role="administratif", roles=["relations_internationales"])
    payload = CampaignLaunchRequestPayload(doublants=[DoublantScore(id_etudiant=99, z_score=1.5)])

    response = campaign.launch_mobility_campaign(payload, user)
    assert response == {"message": "Campagne lancée et scores calculés avec succès."}

    for req in captured:
        assert "NOT IN" not in req.request

    updates = {
        req.params["id"]: req.params["z"]
        for req in captured
        if "UPDATE LNM_etudiant SET mobility_z_score" in req.request and req.params
    }
    assert updates == {99: 1.5, 1: -1.0, 2: 1.0}


def test_move_university_wish_swaps_priorities(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[SQLRequest] = []

    @contextmanager
    def fake_conn() -> Iterator[object]:
        yield object()

    def fake_db(user: User, req: SQLRequest, conn: object | None = None) -> list[dict[str, Any]]:
        captured.append(req)
        if "FROM MOB_campaign" in req.request:
            return [{"wishes_closed_at": None}]
        if "SELECT priority, submission_date" in req.request:
            return [{"priority": 2, "submission_date": None}]
        if "SELECT id_partner_university, id_semestre" in req.request:
            return [{"id_partner_university": 50, "id_semestre": 8}]
        return []

    monkeypatch.setattr(wishes_manage, "get_connection", fake_conn)
    monkeypatch.setattr(lnm_university, "db_request", fake_db)
    user = _make_user(user_id=7)

    result = wishes_manage.move_university_wish(7, 60, 8, "up", user)
    assert result == {"message": "Voeu deplace.", "direction": "up"}
    assert len(captured) == 6  # la phase de saisie, puis les cinq requêtes du déplacement

    with pytest.raises(HTTPException) as exc_info:
        wishes_manage.move_university_wish(7, 60, 8, "sideways", user)
    assert exc_info.value.status_code == 400


def test_export_routes_return_valid_xlsx(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_db(user: User, req: SQLRequest, conn: object | None = None) -> list[dict[str, Any]]:
        if "FROM LNM_filiere" in req.request and "SELECT nom_filiere" in req.request:
            return [{"nom_filiere": "IDU"}]
        if "FROM MOB_partner_university u" in req.request:
            return [
                {
                    "id_partner_university": 1,
                    "university_name": "ETH",
                    "country": "Suisse",
                    "S8_total": 2,
                    "S9_total": 1,
                    "nom_filiere": "IDU",
                    "annee": 4,
                    "filiere_total": 2,
                }
            ]
        if "FROM MOB_assignment a" in req.request:
            return [{"id_partner_university": 1, "id_semestre": 8, "nom_filiere": "IDU"}]
        if "wish_count" in req.request:
            return [
                {
                    "id_etudiant": 1,
                    "nom": "Dupont",
                    "prenom": "Alice",
                    "mail": "a@test.fr",
                    "nom_filiere": "IDU",
                    "nom_statut": "FISE",
                    "mobility_note": 15.0,
                    "mobility_completed": 1,
                    "wish_count": 2,
                    "last_submission_date": "2026-01-01",
                }
            ]
        return []

    monkeypatch.setattr(lnm_university, "db_request", fake_db)
    monkeypatch.setattr(exports_places, "sync_db_remaining_places", lambda _u: None)
    user = _make_user(main_role="administratif", roles=["relations_internationales"])

    async def _read_body(response: StreamingResponse) -> bytes:
        chunks: list[bytes] = []
        async for chunk in response.body_iterator:
            if isinstance(chunk, bytes):
                chunks.append(chunk)
            elif isinstance(chunk, str):
                chunks.append(chunk.encode("utf-8"))
            else:
                chunks.append(bytes(chunk))
        return b"".join(chunks)

    for resp in (
        exports_places.export_admin_places(user),
        exports_diagnostics.export_mobility_diagnostics("validated", user),
        exports_wishes.export_admin_wishes(user),
        exports_wishes.export_admin_assignments(user),
    ):
        assert isinstance(resp, StreamingResponse)
        assert resp.media_type == (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        raw = asyncio.run(_read_body(resp))
        wb = openpyxl.load_workbook(io.BytesIO(raw))
        assert wb.active is not None
        assert wb.active.max_row >= 1
