from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator

from access_control.rules import get_route_rule
from api.dependencies import Rows, db_request, get_current_active_user
from core.calendar_feed import (
    CalendarLinkRefusedError,
    CalendarUnavailableError,
    fetch_calendar_events,
    secure_calendar_url,
)
from core.ical import CalendarEvent
from core.logging import logger
from db.dialect import upsert_clause
from models.request import SQLRequest
from models.user import User

router = APIRouter()

_SELECT_CALENDAR_BY_ROLE: dict[str, str] = {
    "etudiant": """
        SELECT *
        FROM LNM_calendar
        WHERE id_etudiant = :user_id
        ORDER BY url_name ASC;
    """,
    "enseignant": """
        SELECT *
        FROM LNM_calendar
        WHERE id_enseignant = :user_id
        ORDER BY url_name ASC;
    """,
    "administratif": """
        SELECT *
        FROM LNM_calendar
        WHERE id_administratif = :user_id
        ORDER BY url_name ASC;
    """,
}

_INSERT_CALENDAR_BY_ROLE: dict[str, str] = {
    "etudiant": """
        INSERT INTO LNM_calendar (url_name, id_etudiant, url)
        VALUES (:url_name, :user_id, :url)
    """,
    "enseignant": """
        INSERT INTO LNM_calendar (url_name, id_enseignant, url)
        VALUES (:url_name, :user_id, :url)
    """,
    "administratif": """
        INSERT INTO LNM_calendar (url_name, id_administratif, url)
        VALUES (:url_name, :user_id, :url)
    """,
}

_UPDATE_CALENDAR_BY_ROLE: dict[str, str] = {
    "etudiant": """
        UPDATE LNM_calendar
        SET url_name = :url_name,
            url = :url
        WHERE id_calendar = :id_calendar
            AND id_etudiant = :user_id
    """,
    "enseignant": """
        UPDATE LNM_calendar
        SET url_name = :url_name,
            url = :url
        WHERE id_calendar = :id_calendar
            AND id_enseignant = :user_id
    """,
    "administratif": """
        UPDATE LNM_calendar
        SET url_name = :url_name,
            url = :url
        WHERE id_calendar = :id_calendar
            AND id_administratif = :user_id
    """,
}


class CalendarUpdate(BaseModel):
    url: str
    url_name: str = "Planning des cours"

    @field_validator("url")
    @classmethod
    def _host_is_allowed(cls, url: str) -> str:
        return secure_calendar_url(url)


def _upsert_calendar_query(main_role: str | None) -> str:
    """L'ajout d'un calendrier, qui remplace celui du même utilisateur."""
    insert = _calendar_query_for_role(_INSERT_CALENDAR_BY_ROLE, main_role)
    return insert + upsert_clause(f"id_{main_role}", ("url", "url_name"))


def _calendar_query_for_role(queries: dict[str, str], main_role: str | None) -> str:
    query = queries.get(main_role or "")
    if query is None:
        raise HTTPException(status_code=403, detail="Role non autorise pour le calendrier")
    return query


@router.get(
    "/user/{id:int}/calendars",
    tags=["calendar"],
    summary="Get User Calendar URLs",
    description="Returns all ADE iCal URLs for the currently logged-in user",
    response_model=None,
)
def get_user_calendar_urls(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    sql = _calendar_query_for_role(_SELECT_CALENDAR_BY_ROLE, current_user.main_role)
    request = SQLRequest(
        request=sql,
        params={"user_id": id},
        allowedRolesRequester=get_route_rule("GET", "/user/{id}/calendars"),
    )
    return db_request(current_user, request)


@router.get(
    "/user/{id:int}/calendars/events",
    tags=["calendar"],
    summary="Get User Calendar Events",
    description="Downloads the user's iCal calendars and returns their events (times in UTC)",
    responses={
        422: {"description": "Lien d'agenda refusé : son hôte n'est pas autorisé"},
        502: {"description": "Agenda injoignable ou illisible"},
    },
)
def get_user_calendar_events(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[CalendarEvent]:
    events: list[CalendarEvent] = []
    for calendar_link in get_user_calendar_urls(id, current_user):
        try:
            events.extend(fetch_calendar_events(calendar_link["url"]))
        except CalendarLinkRefusedError as error:
            raise HTTPException(status_code=422, detail="Lien d'agenda refusé") from error
        except CalendarUnavailableError as error:
            logger.warning("calendar.unavailable", user_id=current_user.id, reason=str(error))
            raise HTTPException(status_code=502, detail="Agenda injoignable") from error
    return events


@router.post(
    "/user/{id:int}/calendars",
    tags=["calendar"],
    summary="Update User Calendar URL",
    description="Saves a specific iCal URL",
    response_model=None,
)
def add_user_calendar_url(
    id: int,
    data: CalendarUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    sql = _upsert_calendar_query(current_user.main_role)
    request = SQLRequest(
        request=sql,
        params={
            "url_name": data.url_name,
            "user_id": id,
            "url": data.url,
        },
        allowedRolesRequester=get_route_rule("GET", "/user/{id}/calendars"),
    )
    return db_request(current_user, request)


@router.patch(
    "/user/{id:int}/calendars/{id_calendar:int}",
    tags=["calendar"],
    summary="Update User Calendar URL",
    description="Updates a specific iCal URL",
    response_model=None,
)
def update_user_calendar_url(
    id: int,
    id_calendar: int,
    data: CalendarUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    sql = _calendar_query_for_role(_UPDATE_CALENDAR_BY_ROLE, current_user.main_role)
    request = SQLRequest(
        request=sql,
        params={
            "url_name": data.url_name,
            "url": data.url,
            "id_calendar": id_calendar,
            "user_id": id,
        },
        allowedRolesRequester=get_route_rule("GET", "/user/{id}/calendars"),
    )
    return db_request(current_user, request)
