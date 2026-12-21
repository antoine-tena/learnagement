from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from access_control.rules import get_route_rule
from api.dependencies import Rows, db_request, get_current_active_user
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
