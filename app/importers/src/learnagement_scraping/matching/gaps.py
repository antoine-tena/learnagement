"""Les écarts d'un module, calculés par le module Rust des scripts d'origine."""

import json

from learnagement_scraping import _rust
from learnagement_scraping.matching.schemas import Comparison, GapRow, Request, Teacher
from learnagement_scraping.matching.sources import (
    MatchingError,
    events_of_year,
    export_table,
    read_text,
)

SESSION_TYPES = ("CM", "TD", "TP")


def _timetable_hours(request: Request) -> dict[str, float]:
    events = events_of_year(request.edt_paths, request.school_year)
    lessons = _rust.get_lessons_json(json.dumps({"evenements": events}), request.module_code)
    hours: dict[str, float] = json.loads(_rust.get_time_lessons_json(lessons))
    return hours


def _db_module_code(export_text: str, request: Request) -> str:
    """La base code le module avec ou sans le suffixe de sa filière."""
    if request.db_module_code:
        return request.db_module_code
    codes = {row.get("code_module") for row in export_table(export_text, "MAQUETTE_module")}
    code = request.module_code
    return code if code in codes else code.rsplit("_", 1)[0]


def _teacher_part(
    request: Request, maquette_text: str
) -> tuple[dict[str, float], dict[str, float] | None, str | None, Teacher | None]:
    """Heures de la maquette, heures saisies par l'enseignant, titre et enseignant."""
    if request.teacher_id is None:
        hours = json.loads(_rust.get_maquette_direct_json(maquette_text, request.module_code))
        if hours is None:
            raise MatchingError(f"Module absent de la maquette : {request.module_code}")
        return hours, None, None, None
    export_text = read_text(request.export_path)
    found = json.loads(
        _rust.compute_prof_hours_json(
            export_text,
            maquette_text,
            request.teacher_id,
            _db_module_code(export_text, request),
            request.module_code,
        )
    )
    teacher = Teacher(request.teacher_id, found["prof_prenom"], found["prof_nom"])
    return found["heures_maquette"], found["heures_prof"], found["maquette_titre"], teacher


def _row(
    session_type: str,
    curriculum: dict[str, float],
    entered: dict[str, float] | None,
    timetable: dict[str, float],
) -> GapRow:
    expected = float(curriculum.get(session_type.lower()) or 0)
    teacher_hours = None if entered is None else float(entered[session_type])
    scheduled = float(timetable[session_type.lower()])
    return GapRow(
        session_type,
        expected,
        teacher_hours,
        None if teacher_hours is None else teacher_hours - expected,
        scheduled,
        scheduled - expected,
    )


def compare(request: Request) -> Comparison:
    if _rust.adjust_name_module(request.module_code) is None:
        raise MatchingError("Code de module attendu avec son suffixe _IDU ou _PACY.")
    maquette_text = read_text(request.maquette_path)
    try:
        curriculum, entered, title, teacher = _teacher_part(request, maquette_text)
        timetable = _timetable_hours(request)
    except ValueError as exc:
        raise MatchingError(str(exc)) from exc
    typed = sum(timetable[session_type.lower()] for session_type in SESSION_TYPES)
    return Comparison(
        school_year=request.school_year,
        module_code=request.module_code,
        module_title=title,
        teacher=teacher,
        rows=[_row(kind, curriculum, entered, timetable) for kind in SESSION_TYPES],
        other_timetable_hours=timetable["contact_total"] - typed,
    )
