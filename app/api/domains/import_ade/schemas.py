"""Ce que reçoit, garde et rend l'import de l'emploi du temps d'ADE."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

SESSIONS_MAX_COUNT = 10_000
UID_MAX_LENGTH = 255
CALENDAR_MAX_LENGTH = 50
SUMMARY_MAX_LENGTH = 1000
DESCRIPTION_MAX_LENGTH = 10_000


class Element(StrEnum):
    MODULE = "module"
    SESSION_TYPE = "session_type"
    GROUP = "group"
    TEACHER = "teacher"
    LINE = "line"


class Reason(StrEnum):
    NO_MODULE_CODE = "no_module_code"
    UNKNOWN_MODULE = "unknown_module"
    AMBIGUOUS_MODULE = "ambiguous_module"
    NO_SESSION_TYPE = "no_session_type"
    UNKNOWN_SESSION_TYPE = "unknown_session_type"
    AMBIGUOUS_SESSION_TYPE = "ambiguous_session_type"
    UNKNOWN_GROUP = "unknown_group"
    AMBIGUOUS_GROUP = "ambiguous_group"
    UNKNOWN_TEACHER = "unknown_teacher"
    AMBIGUOUS_TEACHER = "ambiguous_teacher"
    UNRECOGNIZED_LINE = "unrecognized_line"


@dataclass(frozen=True)
class Unrecognized:
    element: str
    raw_text: str
    reason: str


@dataclass(frozen=True)
class References:
    """Ce que la base connaît, indexé par la forme comparée."""

    modules: dict[str, int]
    session_types: dict[str, int]
    groups: dict[str, set[int]]
    teachers: dict[str, set[int]]


@dataclass(frozen=True)
class SessionState:
    """Une séance telle que la base la garde ; deux états égaux ne s'écrivent pas."""

    starts_at: datetime
    ends_at: datetime
    module_id: int | None
    session_type_id: int | None
    summary: str
    group_ids: tuple[int, ...]
    teacher_ids: tuple[int, ...]
    unrecognized: tuple[Unrecognized, ...]


@dataclass(frozen=True)
class StoredSession:
    id: int
    uid: str
    state: SessionState
    calendars: frozenset[str]
    snapshot_at: datetime
    cancelled_at: datetime | None
    erased_teacher_ids: frozenset[int]


class AdeSessionIn(BaseModel):
    # Sans les espaces de bord : MySQL tiendrait « a » et « a  » pour le même identifiant.
    uid: Annotated[str, StringConstraints(strip_whitespace=True)] = Field(
        min_length=1, max_length=UID_MAX_LENGTH
    )
    summary: str = Field(max_length=SUMMARY_MAX_LENGTH)
    description: str = Field(default="", max_length=DESCRIPTION_MAX_LENGTH)
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def require_end_after_start(self) -> AdeSessionIn:
        if self.end <= self.start:
            raise ValueError("la fin doit suivre le début")
        return self


class AdeImportPayload(BaseModel):
    """L'instantané complet d'un agenda : une séance absente est une séance retirée."""

    calendar: str = Field(min_length=1, max_length=CALENDAR_MAX_LENGTH)
    snapshot_at: AwareDatetime
    sessions: list[AdeSessionIn] = Field(min_length=1, max_length=SESSIONS_MAX_COUNT)
    allow_mass_cancellation: bool = False

    @field_validator("sessions")
    @classmethod
    def require_unique_uids(cls, sessions: list[AdeSessionIn]) -> list[AdeSessionIn]:
        if len({session.uid for session in sessions}) != len(sessions):
            raise ValueError("un identifiant iCal apparaît deux fois")
        return sessions


class AdeImportResult(BaseModel):
    imported: int = 0
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    moved: int = 0
    cancelled: int = 0
    cancellations_held: int = 0
    unrecognized_sessions: int = 0


class UnrecognizedElementOut(BaseModel):
    element: str
    # Vide une fois le texte effacé (30 jours après la séance).
    raw_text: str
    reason: str


class UnrecognizedSessionOut(BaseModel):
    uid: str
    summary: str
    start: AwareDatetime
    day: date
    elements: list[UnrecognizedElementOut]


class UnrecognizedReport(BaseModel):
    total_sessions: int
    unrecognized_sessions: int
    counts: dict[str, int]
    sessions: list[UnrecognizedSessionOut]
