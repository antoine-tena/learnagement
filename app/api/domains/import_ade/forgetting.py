"""Ce que l'import oublie : les vieux textes non reconnus, les liens effacés à la demande."""

from dataclasses import replace
from datetime import datetime, timedelta

from . import queries
from .description import name_key
from .recognition import naive_utc
from .schemas import References, SessionState, Unrecognized
from .storage import Database

# Après ce délai, le texte d'origine (qui peut porter un nom) est effacé ; la raison reste.
UNRECOGNIZED_TEXT_RETENTION_DAYS = 30
ERASED_TEXT = ""


def text_cutoff(now: datetime) -> datetime:
    """Une séance finie avant cet instant ne garde plus ses textes."""
    return naive_utc(now) - timedelta(days=UNRECOGNIZED_TEXT_RETENTION_DAYS)


def erase_expired_texts(db: Database, cutoff: datetime) -> None:
    """Toutes les séances trop anciennes, qu'elles soient ou non dans l'instantané reçu."""
    db.run(queries.ERASE_EXPIRED_TEXTS_SQL, erased=ERASED_TEXT, cutoff=cutoff)


def without_expired_texts(state: SessionState, cutoff: datetime) -> SessionState:
    """L'état tel que la base le garde après effacement : rien à réécrire au passage suivant."""
    if state.ends_at >= cutoff:
        return state
    blanked = tuple(replace(miss, raw_text=ERASED_TEXT) for miss in state.unrecognized)
    return replace(state, unrecognized=blanked)


def _carries(miss: Unrecognized, names: list[str]) -> bool:
    line = f" {name_key(miss.raw_text)} "
    return any(name in line for name in names)


def without_erased_teachers(
    state: SessionState, teacher_ids: frozenset[int], refs: References
) -> SessionState:
    """Ni lien ni ligne pour les enseignants qui ont fait effacer cette séance."""
    if not teacher_ids:
        return state
    names = [f" {key} " for key, ids in refs.teachers.items() if key and ids & teacher_ids]
    return replace(
        state,
        teacher_ids=tuple(linked for linked in state.teacher_ids if linked not in teacher_ids),
        unrecognized=tuple(miss for miss in state.unrecognized if not _carries(miss, names)),
    )
