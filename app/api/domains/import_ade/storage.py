"""Lit et écrit les séances prévues dans la transaction de l'appelant."""

from collections import defaultdict
from dataclasses import asdict
from datetime import datetime
from typing import Any

from sqlalchemy import Connection

from api.dependencies import Rows, db_request
from models.request import SQLRequest
from models.user import User

from . import queries
from .description import group_key, name_key
from .schemas import References, SessionState, StoredSession, Unrecognized


class Database:
    """Les requêtes de l'import, pour un même utilisateur et une même transaction."""

    def __init__(self, user: User, conn: Connection) -> None:
        self._user = user
        self._conn = conn

    def run(self, sql: str, **params: Any) -> Rows:  # noqa: ANN401 (valeurs SQL)
        request = SQLRequest(request=sql, params=params, allowedRolesRequester=queries.IMPORT_ROLES)
        return db_request(self._user, request, conn=self._conn)


def as_datetime(value: datetime | str) -> datetime:
    """SQLite rend une date en texte, les autres pilotes en `datetime`."""
    return value if isinstance(value, datetime) else datetime.fromisoformat(value)


def _ids_by_key(rows: Rows, key_of: Any) -> dict[str, set[int]]:  # noqa: ANN401 (fonction)
    ids: defaultdict[str, set[int]] = defaultdict(set)
    for row in rows:
        for key in key_of(row):
            ids[key].add(row["id"])
    return dict(ids)


def load_references(db: Database) -> References:
    return References(
        modules={row["label"].upper(): row["id"] for row in db.run(queries.GET_MODULES_SQL)},
        session_types={
            row["label"].upper(): row["id"] for row in db.run(queries.GET_SESSION_TYPES_SQL)
        },
        groups=_ids_by_key(db.run(queries.GET_GROUPS_SQL), lambda row: [group_key(row["label"])]),
        teachers=_ids_by_key(
            db.run(queries.GET_TEACHERS_SQL),
            lambda row: [
                name_key(f"{row['last_name']} {row['first_name']}"),
                name_key(f"{row['first_name']} {row['last_name']}"),
            ],
        ),
    )


def _linked(db: Database, sql: str) -> defaultdict[int, set[Any]]:
    by_session: defaultdict[int, set[Any]] = defaultdict(set)
    for row in db.run(sql):
        by_session[row["id"]].add(row["linked"])
    return by_session


def _unrecognized_by_session(db: Database) -> defaultdict[int, list[Unrecognized]]:
    by_session: defaultdict[int, list[Unrecognized]] = defaultdict(list)
    for row in db.run(queries.GET_SESSION_UNRECOGNIZED_SQL):
        miss = Unrecognized(row["element"], row["raw_text"], row["reason"])
        by_session[row["id"]].append(miss)
    return by_session


def load_sessions(db: Database) -> dict[str, StoredSession]:
    """Toutes les séances gardées, par UID."""
    calendars = _linked(db, queries.GET_SESSION_CALENDARS_SQL)
    groups = _linked(db, queries.GET_SESSION_GROUPS_SQL)
    teachers = _linked(db, queries.GET_SESSION_TEACHERS_SQL)
    unrecognized = _unrecognized_by_session(db)
    erased = _linked(db, queries.GET_SESSION_ERASED_TEACHERS_SQL)
    sessions = {}
    for row in db.run(queries.GET_SESSIONS_SQL):
        state = SessionState(
            as_datetime(row["starts_at"]),
            as_datetime(row["ends_at"]),
            row["module_id"],
            row["session_type_id"],
            row["summary"],
            tuple(sorted(groups[row["id"]])),
            tuple(sorted(teachers[row["id"]])),
            tuple(unrecognized[row["id"]]),
        )
        cancelled_at = row["cancelled_at"]
        sessions[row["uid"]] = StoredSession(
            row["id"],
            row["uid"],
            state,
            frozenset(calendars[row["id"]]),
            as_datetime(row["snapshot_at"]),
            None if cancelled_at is None else as_datetime(cancelled_at),
            frozenset(erased[row["id"]]),
        )
    return sessions


def _session_params(state: SessionState, snapshot_at: datetime) -> dict[str, Any]:
    return {
        "starts_at": state.starts_at,
        "ends_at": state.ends_at,
        "module_id": state.module_id,
        "session_type_id": state.session_type_id,
        "summary": state.summary,
        "snapshot_at": snapshot_at,
    }


def _replace_details(db: Database, session_id: int, state: SessionState) -> None:
    for delete, insert, linked_ids in (
        (queries.DELETE_GROUPS_SQL, queries.INSERT_GROUP_SQL, state.group_ids),
        (queries.DELETE_TEACHERS_SQL, queries.INSERT_TEACHER_SQL, state.teacher_ids),
    ):
        db.run(delete, id=session_id)
        for linked in linked_ids:
            db.run(insert, id=session_id, linked=linked)
    db.run(queries.DELETE_UNRECOGNIZED_SQL, id=session_id)
    for line_number, miss in enumerate(state.unrecognized):
        db.run(
            queries.INSERT_UNRECOGNIZED_SQL, id=session_id, line_number=line_number, **asdict(miss)
        )


def insert_session(db: Database, uid: str, state: SessionState, snapshot_at: datetime) -> int:
    db.run(queries.INSERT_SESSION_SQL, uid=uid, **_session_params(state, snapshot_at))
    session_id = int(db.run(queries.GET_SESSION_ID_SQL, uid=uid)[0]["id"])
    _replace_details(db, session_id, state)
    return session_id


def update_session(
    db: Database, session_id: int, state: SessionState, snapshot_at: datetime
) -> None:
    db.run(queries.UPDATE_SESSION_SQL, id=session_id, **_session_params(state, snapshot_at))
    _replace_details(db, session_id, state)
