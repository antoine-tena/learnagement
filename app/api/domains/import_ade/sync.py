"""Applique l'instantané d'un agenda : créer, mettre à jour, déplacer, annuler."""

from datetime import datetime

from fastapi import HTTPException, status

from . import queries
from .forgetting import (
    erase_expired_texts,
    text_cutoff,
    without_erased_teachers,
    without_expired_texts,
)
from .recognition import naive_utc, recognize
from .schemas import (
    AdeImportPayload,
    AdeImportResult,
    AdeSessionIn,
    References,
    SessionState,
    StoredSession,
)
from .storage import (
    Database,
    as_datetime,
    insert_session,
    load_references,
    load_sessions,
    update_session,
)

# Au-delà de ces deux seuils à la fois, l'instantané est tenu pour partiel : rien n'est annulé.
MASS_CANCELLATION_MIN_COUNT = 10
MASS_CANCELLATION_RATIO = 0.5


def _accept_snapshot(db: Database, calendar: str, snapshot_at: datetime) -> None:
    """Retient la date de l'instantané ; un plus ancien que le dernier appliqué est refusé."""
    known = db.run(queries.GET_CALENDAR_SNAPSHOT_SQL, calendar=calendar)
    if not known:
        db.run(queries.INSERT_CALENDAR_SNAPSHOT_SQL, calendar=calendar, snapshot_at=snapshot_at)
        return
    if snapshot_at < as_datetime(known[0]["snapshot_at"]):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un instantané plus récent de cet agenda a déjà été importé",
        )
    db.run(queries.UPDATE_CALENDAR_SNAPSHOT_SQL, calendar=calendar, snapshot_at=snapshot_at)


def _reconcile(
    db: Database,
    stored: StoredSession,
    state: SessionState,
    calendar: str,
    snapshot_at: datetime,
    result: AdeImportResult,
) -> None:
    is_older = snapshot_at < stored.snapshot_at
    if calendar not in stored.calendars and not (is_older and stored.cancelled_at):
        db.run(queries.INSERT_CALENDAR_LINK_SQL, id=stored.id, calendar=calendar)
    # Un autre agenda a déjà donné un état plus récent de ce cours commun : il reste.
    if is_older or (stored.state == state and stored.cancelled_at is None):
        result.unchanged += 1
        return
    if (stored.state.starts_at, stored.state.ends_at) != (state.starts_at, state.ends_at):
        db.run(
            queries.INSERT_MOVE_SQL,
            id=stored.id,
            previous_date=stored.state.starts_at,
            previous_end_date=stored.state.ends_at,
            moved_at=snapshot_at,
        )
        result.moved += 1
    update_session(db, stored.id, state, snapshot_at)
    result.updated += 1


def _cancel_absent(
    db: Database,
    payload: AdeImportPayload,
    sessions: dict[str, StoredSession],
    result: AdeImportResult,
) -> None:
    """Retire de l'agenda les séances à venir qu'il ne contient plus ; le passé reste."""
    snapshot_at = naive_utc(payload.snapshot_at)
    upcoming = [
        stored
        for stored in sessions.values()
        if payload.calendar in stored.calendars
        and stored.cancelled_at is None
        and stored.state.starts_at > snapshot_at
    ]
    present = {session.uid for session in payload.sessions}
    absent = [stored for stored in upcoming if stored.uid not in present]
    is_partial = len(absent) > max(
        MASS_CANCELLATION_MIN_COUNT, len(upcoming) * MASS_CANCELLATION_RATIO
    )
    if is_partial and not payload.allow_mass_cancellation:
        result.cancellations_held = len(absent)
        return
    for stored in absent:
        db.run(queries.DELETE_CALENDAR_LINK_SQL, id=stored.id, calendar=payload.calendar)
        if stored.calendars == {payload.calendar}:
            db.run(queries.CANCEL_SESSION_SQL, id=stored.id, snapshot_at=snapshot_at)
            result.cancelled += 1


def _state_to_keep(
    session: AdeSessionIn, stored: StoredSession | None, refs: References, cutoff: datetime
) -> SessionState:
    state = recognize(session, refs)
    if stored is not None:
        state = without_erased_teachers(state, stored.erased_teacher_ids, refs)
    return without_expired_texts(state, cutoff)


def apply_snapshot(db: Database, payload: AdeImportPayload, now: datetime) -> AdeImportResult:
    snapshot_at = naive_utc(payload.snapshot_at)
    _accept_snapshot(db, payload.calendar, snapshot_at)
    cutoff = text_cutoff(now)
    erase_expired_texts(db, cutoff)
    references = load_references(db)
    sessions = load_sessions(db)
    result = AdeImportResult(imported=len(payload.sessions))
    for session in payload.sessions:
        stored = sessions.get(session.uid)
        state = _state_to_keep(session, stored, references, cutoff)
        result.unrecognized_sessions += bool(state.unrecognized)
        if stored is None:
            session_id = insert_session(db, session.uid, state, snapshot_at)
            db.run(queries.INSERT_CALENDAR_LINK_SQL, id=session_id, calendar=payload.calendar)
            result.created += 1
        else:
            _reconcile(db, stored, state, payload.calendar, snapshot_at, result)
    _cancel_absent(db, payload, sessions, result)
    return result
