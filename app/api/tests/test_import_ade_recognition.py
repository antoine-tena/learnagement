"""Les règles de reconnaissance d'un événement ADE (learnagement#T-110)."""

from dataclasses import replace
from typing import Any

import pytest

from domains.import_ade.description import name_key
from domains.import_ade.recognition import recognize
from domains.import_ade.schemas import AdeSessionIn, References, SessionState, Unrecognized
from tests.ade_helpers import ade_event

REFERENCES = References(
    modules={"INFO732_IDU": 1, "MATH501": 2, "INFO633_IDU": 3, "INFO633_SNI": 4},
    session_types={"CM": 1, "TD": 2, "TP": 3, "EXAM": 4},
    groups={"IDU4": {10}, "IDU4TD1": {11}, "SNI4": {13}, "DOUBLE": {14, 15}},
    teachers={"FICTIF CAMILLE": {20}, "IMAGINE LEA": {21}, "HOMONYME SAM": {22, 23}},
)


def _recognized(**event: Any) -> SessionState:  # noqa: ANN401
    return recognize(AdeSessionIn(**ade_event("uid", **event)), REFERENCES)


def test_known_module_type_group_and_teacher() -> None:
    state = _recognized(
        summary="INFO732 Bases de données (CM)",
        lines=("FICTIF CAMILLE (provisoire)", "IDU-4-Promo", "12345", "IDU4 TD1", "IMAGINÉ Léa"),
    )
    assert state.module_id == 1
    assert state.session_type_id == 1
    assert state.group_ids == (10, 11)
    assert state.teacher_ids == (20, 21)
    assert state.unrecognized == ()


@pytest.mark.parametrize(
    ("line", "element", "reason"),
    [
        ("IDU-4-A1", "group", "unknown_group"),
        ("MECA-FISE-4", "group", "unknown_group"),
        ("DOUBLE", "group", "ambiguous_group"),
        ("INCONNU Dominique", "teacher", "unknown_teacher"),
        ("HOMONYME SAM", "teacher", "ambiguous_teacher"),
        ("Remarque diverse", "line", "unrecognized_line"),
    ],
)
def test_unknown_line_is_kept_with_its_text_and_a_reason(
    line: str, element: str, reason: str
) -> None:
    state = _recognized(lines=(line,))
    assert state.unrecognized == (Unrecognized(element, line, reason),)
    assert state.group_ids == ()
    assert state.teacher_ids == ()


@pytest.mark.parametrize(
    ("summary", "module_id", "raw_text", "reason"),
    [
        ("PHYS999 Optique (CM)", None, "PHYS999", "unknown_module"),
        ("Réunion de rentrée (CM)", None, "Réunion de rentrée (CM)", "no_module_code"),
        (
            "INFO732 et MATH501 (CM)",
            None,
            "INFO732 et MATH501 (CM)",
            "ambiguous_module",
        ),
    ],
)
def test_module_is_never_guessed(summary: str, module_id: None, raw_text: str, reason: str) -> None:
    state = _recognized(summary=summary, lines=())
    assert state.module_id == module_id
    assert Unrecognized("module", raw_text, reason) in state.unrecognized


@pytest.mark.parametrize(
    ("lines", "module_id"),
    [(("IDU-4",), 3), (("SNI-4",), 4), (("IDU-4", "SNI-4"), None), ((), None)],
)
def test_groups_of_the_session_choose_between_two_programs(
    lines: tuple[str, ...], module_id: int | None
) -> None:
    assert _recognized(summary="INFO633 Réseaux (TD)", lines=lines).module_id == module_id


@pytest.mark.parametrize(
    ("summary", "session_type_id", "missed"),
    [
        ("INFO732 TD SQL", 2, None),
        ("INFO732 Partiel (EXAMEN)", 4, None),
        ("MATH501_PACY Algèbre (TP)", 3, None),
        ("INFO732 Projet (REUNION)", None, ("REUNION", "unknown_session_type")),
        ("INFO732 Indexation", None, ("INFO732 Indexation", "no_session_type")),
        ("INFO732 CM et TD", None, ("INFO732 CM et TD", "ambiguous_session_type")),
    ],
)
def test_session_type(
    summary: str, session_type_id: int | None, missed: tuple[str, str] | None
) -> None:
    state = _recognized(summary=summary, lines=())
    assert state.session_type_id == session_type_id
    found = [(m.raw_text, m.reason) for m in state.unrecognized if m.element == "session_type"]
    assert found == ([missed] if missed else [])


def test_export_stamp_changes_nothing() -> None:
    first = _recognized(exported="01/10/2026 04:00")
    second = _recognized(exported="02/10/2026 04:00")
    assert first == second


@pytest.mark.parametrize("line", ["OEILLET Camille", "ŒILLET CAMILLE"])
def test_ligature_of_a_name_is_compared_as_two_letters(line: str) -> None:
    references = replace(REFERENCES, teachers={name_key("Œillet Camille"): {30}})
    state = recognize(AdeSessionIn(**ade_event("uid", lines=(line,))), references)
    assert state.teacher_ids == (30,)
