"""Du texte d'un événement ADE aux identifiants de la base."""

import re
from dataclasses import replace
from datetime import UTC, datetime

from .description import PROVISIONAL_PATTERN, description_lines, group_key, name_key
from .module_rules import (
    PARENTHESIZED_END_PATTERN,
    match_module,
    match_session_type,
    module_codes,
)
from .schemas import (
    AdeSessionIn,
    Element,
    Reason,
    References,
    SessionState,
    Unrecognized,
)

RAW_TEXT_MAX_LENGTH = 255
RESOURCE_ID_PATTERN = re.compile(r"^\d+$")
GROUP_SHAPE_PATTERN = re.compile(
    r"^[A-Z]{2,}[A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)+$|^[A-Z]{2,}\d[A-Za-z0-9_-]*$"
)
# « NOM Prénom » : le premier mot tout en majuscules, au moins deux mots.
PERSON_SHAPE_PATTERN = re.compile(r"^[A-ZÀ-ÖØ-ÞŒ'-]{2,}(?: +[A-Za-zÀ-ÿŒœ'-]+)+$")

type Matches = tuple[set[int], set[int], list[Unrecognized]]


def _is_title(line: str, summary: str) -> bool:
    return (
        name_key(line) == name_key(summary)
        or bool(module_codes(line))
        or bool(PARENTHESIZED_END_PATTERN.search(PROVISIONAL_PATTERN.sub("", line)))
    )


def split_title(description: str, summary: str) -> tuple[str, list[str]]:
    """Le titre, quand la première ligne en est un, et les autres lignes."""
    lines = description_lines(description)
    title = lines[0] if lines and _is_title(lines[0], summary) else ""
    rest = [line for line in lines if line != title and name_key(line) != name_key(summary)]
    return title, rest


def _unrecognized_line(line: str) -> Unrecognized:
    if GROUP_SHAPE_PATTERN.match(line):
        return Unrecognized(Element.GROUP.value, line, Reason.UNKNOWN_GROUP.value)
    if PERSON_SHAPE_PATTERN.match(PROVISIONAL_PATTERN.sub("", line).strip()):
        return Unrecognized(Element.TEACHER.value, line, Reason.UNKNOWN_TEACHER.value)
    return Unrecognized(Element.LINE.value, line, Reason.UNRECOGNIZED_LINE.value)


def _classify(line: str, refs: References, matches: Matches) -> None:
    group_ids, teacher_ids, missed = matches
    for known, key, found, element, reason in (
        (refs.groups, group_key(line), group_ids, Element.GROUP, Reason.AMBIGUOUS_GROUP),
        (refs.teachers, name_key(line), teacher_ids, Element.TEACHER, Reason.AMBIGUOUS_TEACHER),
    ):
        if ids := known.get(key):
            if len(ids) == 1:
                found.update(ids)
            else:
                missed.append(Unrecognized(element.value, line, reason.value))
            return
    missed.append(_unrecognized_line(line))


def naive_utc(instant: datetime) -> datetime:
    """La forme gardée en base : UTC sans fuseau, à la seconde."""
    return instant.astimezone(UTC).replace(tzinfo=None, microsecond=0)


def recognize(session: AdeSessionIn, refs: References) -> SessionState:
    title, lines = split_title(session.description, session.summary)
    module_id, module_miss = match_module(title, session.summary, lines, refs)
    type_id, type_miss = match_session_type(title, session.summary, refs)
    matches: Matches = (set(), set(), [miss for miss in (module_miss, type_miss) if miss])
    for line in lines:
        if not RESOURCE_ID_PATTERN.match(line):
            _classify(line, refs, matches)
    group_ids, teacher_ids, missed = matches
    return SessionState(
        starts_at=naive_utc(session.start),
        ends_at=naive_utc(session.end),
        module_id=module_id,
        session_type_id=type_id,
        summary=session.summary[:RAW_TEXT_MAX_LENGTH],
        group_ids=tuple(sorted(group_ids)),
        teacher_ids=tuple(sorted(teacher_ids)),
        unrecognized=tuple(
            replace(miss, raw_text=miss.raw_text[:RAW_TEXT_MAX_LENGTH]) for miss in missed
        ),
    )
