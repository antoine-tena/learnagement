"""Schémas Pydantic pour l'affectation de mobilité internationale."""

import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import AfterValidator, BaseModel, field_validator

SCHOOL_YEAR_PATTERN = re.compile(r"([0-9]{4})-([0-9]{4})")


def _check_school_year(school_year: str) -> str:
    years = SCHOOL_YEAR_PATTERN.fullmatch(school_year)
    if not years or int(years[2]) != int(years[1]) + 1:
        raise ValueError("année scolaire attendue comme 2026-2027")
    return school_year


SchoolYear = Annotated[str, AfterValidator(_check_school_year)]


class CurrentSchoolYear(BaseModel):
    annee_scolaire: SchoolYear


class MobilityQuota(BaseModel):
    id_filiere: int
    id_semestre: int
    places: int


class AssignmentRunPayload(BaseModel):
    annee_eligible: int = 4
    annee_scolaire: SchoolYear
    mobility_quotas: list[MobilityQuota] = []


class MobilityQuotasUpdatePayload(BaseModel):
    annee_scolaire: SchoolYear
    quotas: list[MobilityQuota]


class RunState(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ABANDONED = "abandoned"


class RunErrorCode(StrEnum):
    INTERNAL = "internal"
    INTERRUPTED = "interrupted"


# Ce que la page lit : ni trace technique ni donnée personnelle.
RUN_ERROR_MESSAGES = {
    RunErrorCode.INTERNAL: (
        "L'affectation a échoué, aucune affectation n'a été modifiée. "
        "Le détail est dans le journal de l'API."
    ),
    RunErrorCode.INTERRUPTED: (
        "Le calcul a été interrompu, aucune affectation n'a été modifiée. Relancez-le."
    ),
}


class AssignmentRunStatus(BaseModel):
    """Le dernier lancement ; sans aucun lancement, `state` et `run_id` sont vides."""

    is_running: bool = False
    progress: int = 0
    step: str = ""
    error: str | None = None
    error_code: RunErrorCode | None = None
    state: RunState | None = None
    run_id: int | None = None
    requested_by: int | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    parameters: AssignmentRunPayload | None = None
    eligible_count: int | None = None
    assigned_count: int | None = None

    @field_validator("started_at", "finished_at")
    @classmethod
    def _mark_as_utc(cls, moment: datetime | None) -> datetime | None:
        return moment.replace(tzinfo=UTC) if moment else None

    @classmethod
    def from_row(cls, row: dict[str, Any] | None) -> Self:
        """Lit une ligne de MOB_assignment_run ; un lancement mort s'y lit abandonné."""
        if row is None:
            return cls()
        is_stale = bool(row["is_stale"])
        state = RunState.ABANDONED if is_stale else RunState(row["state"])
        error_code = RunErrorCode.INTERRUPTED if is_stale else row["error_code"]
        return cls(
            is_running=state is RunState.RUNNING,
            state=state,
            error_code=error_code,
            error=RUN_ERROR_MESSAGES[RunErrorCode(error_code)] if error_code else None,
            run_id=row["id_assignment_run"],
            parameters=AssignmentRunPayload.model_validate_json(row["parameters"]),
            **{
                name: row[name]
                for name in ("progress", "step", "requested_by", "started_at", "finished_at")
            },
            eligible_count=row["eligible_count"],
            assigned_count=row["assigned_count"],
        )
