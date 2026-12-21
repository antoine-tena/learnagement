"""La part non reconnue des séances à venir ou passées, annulées exceptées."""

from collections import Counter
from datetime import UTC
from itertools import groupby

from api.dependencies import Rows
from core.clock import CAMPUS_TIME_ZONE

from . import queries
from .schemas import UnrecognizedElementOut, UnrecognizedReport, UnrecognizedSessionOut
from .storage import Database, as_datetime


def _session(uid: str, rows: Rows) -> UnrecognizedSessionOut:
    starts_at = as_datetime(rows[0]["starts_at"]).replace(tzinfo=UTC)
    return UnrecognizedSessionOut(
        uid=uid,
        summary=rows[0]["summary"],
        start=starts_at,
        day=starts_at.astimezone(CAMPUS_TIME_ZONE).date(),
        elements=[UnrecognizedElementOut.model_validate(row) for row in rows],
    )


def unrecognized_report(db: Database, limit: int, offset: int) -> UnrecognizedReport:
    rows = db.run(queries.GET_UNRECOGNIZED_REPORT_SQL)
    by_uid = [(uid, list(lines)) for uid, lines in groupby(rows, key=lambda row: row["uid"])]
    return UnrecognizedReport(
        total_sessions=db.run(queries.COUNT_LIVE_SESSIONS_SQL)[0]["total"],
        unrecognized_sessions=len(by_uid),
        counts=dict(Counter(row["element"] for row in rows)),
        sessions=[_session(uid, lines) for uid, lines in by_uid[offset : offset + limit]],
    )
