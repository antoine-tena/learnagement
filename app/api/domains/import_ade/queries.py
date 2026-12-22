"""Les requêtes de l'import d'ADE, toutes dans la même transaction."""

from access_control.rules import get_route_rule

ROUTE_SESSIONS = "/import/ade/sessions"
ROUTE_UNRECOGNIZED = "/import/ade/unrecognized"
IMPORT_ROLES = get_route_rule("POST", ROUTE_SESSIONS)

GET_MODULES_SQL = "SELECT id_module AS id, code_module AS label FROM MAQUETTE_module"
GET_SESSION_TYPES_SQL = "SELECT id_seance_type AS id, type AS label FROM LNM_seance_type"
GET_GROUPS_SQL = "SELECT id_groupe AS id, nom_groupe AS label FROM LNM_groupe"
GET_TEACHERS_SQL = (
    "SELECT id_enseignant AS id, nom AS last_name, prenom AS first_name FROM LNM_enseignant"
)

GET_SESSIONS_SQL = """
    SELECT id_seance_planned AS id, ical_uid AS uid, date AS starts_at, end_date AS ends_at,
           id_module AS module_id, id_seance_type AS session_type_id, summary,
           snapshot_at, cancelled_at
    FROM EXT_seance_planned
"""
GET_SESSION_CALENDARS_SQL = (
    "SELECT id_seance_planned AS id, calendar AS linked FROM EXT_seance_planned_as_calendar"
)
GET_SESSION_GROUPS_SQL = (
    "SELECT id_seance_planned AS id, id_groupe AS linked FROM EXT_seance_planned_as_groupe"
)
GET_SESSION_TEACHERS_SQL = (
    "SELECT id_seance_planned AS id, id_enseignant AS linked FROM EXT_seance_planned_as_enseignant"
)
GET_SESSION_ERASED_TEACHERS_SQL = (
    "SELECT id_seance_planned AS id, id_enseignant AS linked "
    "FROM EXT_seance_planned_erased_enseignant"
)
ERASE_EXPIRED_TEXTS_SQL = """
    UPDATE EXT_seance_planned_unrecognized
    SET raw_text = :erased
    WHERE raw_text <> :erased AND id_seance_planned IN
        (SELECT id_seance_planned FROM EXT_seance_planned WHERE end_date < :cutoff)
"""
GET_SESSION_UNRECOGNIZED_SQL = """
    SELECT id_seance_planned AS id, element, raw_text, reason
    FROM EXT_seance_planned_unrecognized
    ORDER BY id_seance_planned, line_number
"""

INSERT_SESSION_SQL = """
    INSERT INTO EXT_seance_planned
        (ical_uid, date, end_date, id_module, id_seance_type, summary, snapshot_at)
    VALUES (:uid, :starts_at, :ends_at, :module_id, :session_type_id, :summary, :snapshot_at)
"""
GET_SESSION_ID_SQL = "SELECT id_seance_planned AS id FROM EXT_seance_planned WHERE ical_uid = :uid"
UPDATE_SESSION_SQL = """
    UPDATE EXT_seance_planned
    SET date = :starts_at, end_date = :ends_at, id_module = :module_id,
        id_seance_type = :session_type_id, summary = :summary, snapshot_at = :snapshot_at,
        cancelled_at = NULL
    WHERE id_seance_planned = :id
"""
CANCEL_SESSION_SQL = """
    UPDATE EXT_seance_planned SET cancelled_at = :snapshot_at, snapshot_at = :snapshot_at
    WHERE id_seance_planned = :id
"""
INSERT_MOVE_SQL = """
    INSERT INTO EXT_seance_planned_move
        (id_seance_planned, previous_date, previous_end_date, moved_at)
    VALUES (:id, :previous_date, :previous_end_date, :moved_at)
"""

INSERT_CALENDAR_LINK_SQL = (
    "INSERT INTO EXT_seance_planned_as_calendar (id_seance_planned, calendar) "
    "VALUES (:id, :calendar)"
)
DELETE_CALENDAR_LINK_SQL = (
    "DELETE FROM EXT_seance_planned_as_calendar "
    "WHERE id_seance_planned = :id AND calendar = :calendar"
)
DELETE_GROUPS_SQL = "DELETE FROM EXT_seance_planned_as_groupe WHERE id_seance_planned = :id"
INSERT_GROUP_SQL = (
    "INSERT INTO EXT_seance_planned_as_groupe (id_seance_planned, id_groupe) VALUES (:id, :linked)"
)
DELETE_TEACHERS_SQL = "DELETE FROM EXT_seance_planned_as_enseignant WHERE id_seance_planned = :id"
INSERT_TEACHER_SQL = (
    "INSERT INTO EXT_seance_planned_as_enseignant (id_seance_planned, id_enseignant) "
    "VALUES (:id, :linked)"
)
DELETE_UNRECOGNIZED_SQL = (
    "DELETE FROM EXT_seance_planned_unrecognized WHERE id_seance_planned = :id"
)
INSERT_UNRECOGNIZED_SQL = """
    INSERT INTO EXT_seance_planned_unrecognized
        (id_seance_planned, line_number, element, raw_text, reason)
    VALUES (:id, :line_number, :element, :raw_text, :reason)
"""

GET_CALENDAR_SNAPSHOT_SQL = "SELECT snapshot_at FROM EXT_calendar_import WHERE calendar = :calendar"
INSERT_CALENDAR_SNAPSHOT_SQL = (
    "INSERT INTO EXT_calendar_import (calendar, snapshot_at) VALUES (:calendar, :snapshot_at)"
)
UPDATE_CALENDAR_SNAPSHOT_SQL = (
    "UPDATE EXT_calendar_import SET snapshot_at = :snapshot_at WHERE calendar = :calendar"
)

COUNT_LIVE_SESSIONS_SQL = (
    "SELECT COUNT(*) AS total FROM EXT_seance_planned WHERE cancelled_at IS NULL"
)
GET_UNRECOGNIZED_REPORT_SQL = """
    SELECT EXT_seance_planned.ical_uid AS uid, EXT_seance_planned.summary,
           EXT_seance_planned.date AS starts_at, EXT_seance_planned_unrecognized.element,
           EXT_seance_planned_unrecognized.raw_text, EXT_seance_planned_unrecognized.reason
    FROM EXT_seance_planned_unrecognized
    JOIN EXT_seance_planned
        ON EXT_seance_planned.id_seance_planned = EXT_seance_planned_unrecognized.id_seance_planned
    WHERE EXT_seance_planned.cancelled_at IS NULL
    ORDER BY EXT_seance_planned.date, EXT_seance_planned.ical_uid,
             EXT_seance_planned_unrecognized.line_number
"""

# Lues par l'extraction des droits (`system.access_auth`)
ACCESS_QUERIES = {
    name.removesuffix("_SQL").lower(): {"request": sql, "allowedRolesRequester": IMPORT_ROLES}
    for name, sql in tuple(globals().items())
    if name.endswith("_SQL")
}
