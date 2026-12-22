"""Ce que la comparaison lit et ce qu'elle rend."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Request:
    school_year: str
    module_code: str
    maquette_path: Path
    edt_paths: list[Path]
    export_path: Path
    teacher_id: str | None = None
    db_module_code: str | None = None


@dataclass(frozen=True)
class GapRow:
    """Les heures d'un type de séance ; un écart est « mesuré moins maquette »."""

    session_type: str
    curriculum_hours: float
    teacher_hours: float | None
    teacher_gap_hours: float | None
    timetable_hours: float
    timetable_gap_hours: float


@dataclass(frozen=True)
class Teacher:
    id: str
    first_name: str
    last_name: str


@dataclass(frozen=True)
class Comparison:
    school_year: str
    module_code: str
    module_title: str | None
    teacher: Teacher | None
    rows: list[GapRow]
    other_timetable_hours: float
