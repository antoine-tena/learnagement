"""Comportement du module Rust sur les dates des exports ADE, figé au caractère près."""

from __future__ import annotations

import json
from typing import Any

import pytest

from learnagement_scraping import _rust

REFS = json.dumps(
    {
        "enseignants": [],
        "salles": [],
        "groupes": [],
        "filieres": ["IDU"],
        "statuts": [],
        "types_cours": [],
    }
)
DATE_FIELDS = (
    "debut",
    "fin",
    "debut_utc",
    "fin_utc",
    "date",
    "jour_semaine",
    "duree_minutes",
)
INVALID = "input contains invalid characters"
OUT_OF_RANGE = "input is out of range"
TOO_SHORT = "premature end of input"
TOO_LONG = "trailing input"


def _calendar(start_line: str, end_line: str) -> str:
    return (
        "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:u\nSUMMARY:s\nDESCRIPTION:c (TD)\\nIDU-4\n"
        f"{start_line}\n{end_line}\nEND:VEVENT\nEND:VCALENDAR"
    )


def _dates(start: str, end: str) -> list[Any]:
    text = _calendar(f"DTSTART:{start}", f"DTEND:{end}")
    event = json.loads(_rust.analyser_ics_json(text, REFS, "IDU", 0))["events"][0]
    return [event[field] for field in DATE_FIELDS]


def _problems(start_line: str, end_line: str = "DTEND:20301231T000000Z") -> list[str]:
    with pytest.raises(ValueError) as error:
        _rust.valider_ics_json(_calendar(start_line, end_line))
    problems: list[str] = json.loads(str(error.value))["details"]["problemes"]
    return problems


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        pytest.param(
            "20261110T100000Z",
            "20261110T120000Z",
            [
                "2026-11-10T11:00:00+01:00",
                "2026-11-10T13:00:00+01:00",
                "2026-11-10T10:00:00+00:00",
                "2026-11-10T12:00:00+00:00",
                "2026-11-10",
                "Tuesday",
                120,
            ],
            id="utc-winter",
        ),
        pytest.param(
            "20260710T223000Z",
            "20260710T233059Z",
            [
                "2026-07-11T00:30:00+02:00",
                "2026-07-11T01:30:59+02:00",
                "2026-07-10T22:30:00+00:00",
                "2026-07-10T23:30:59+00:00",
                "2026-07-11",
                "Saturday",
                60,
            ],
            id="utc-summer-next-day-in-paris",
        ),
        pytest.param(
            "20260329T005959Z",
            "20260329T010000Z",
            [
                "2026-03-29T01:59:59+01:00",
                "2026-03-29T03:00:00+02:00",
                "2026-03-29T00:59:59+00:00",
                "2026-03-29T01:00:00+00:00",
                "2026-03-29",
                "Sunday",
                0,
            ],
            id="spring-forward-skips-two-oclock",
        ),
        pytest.param(
            "20261025T003000Z",
            "20261025T013000Z",
            [
                "2026-10-25T02:30:00+02:00",
                "2026-10-25T02:30:00+01:00",
                "2026-10-25T00:30:00+00:00",
                "2026-10-25T01:30:00+00:00",
                "2026-10-25",
                "Sunday",
                60,
            ],
            id="fall-back-repeats-two-oclock",
        ),
        pytest.param(
            "19000101T120000Z",
            "19000101T130000Z",
            [
                "1900-01-01T12:09:21+00:09",
                "1900-01-01T13:09:21+00:09",
                "1900-01-01T12:00:00+00:00",
                "1900-01-01T13:00:00+00:00",
                "1900-01-01",
                "Monday",
                60,
            ],
            id="local-mean-time-offset-rounded-to-the-minute",
        ),
    ],
)
def test_written_dates(start: str, end: str, expected: list[Any]) -> None:
    assert _dates(start, end) == expected


@pytest.mark.parametrize(
    "value",
    [
        " 20261110T100000Z",
        "20261110T 100000Z",
        "2026 11 10T10 00 00Z",
        "+2026 1110T100000Z",
    ],
)
def test_spaces_before_a_number_are_accepted(value: str) -> None:
    assert _dates(value, "20261110T120000Z")[2] == "2026-11-10T10:00:00+00:00"


def test_one_digit_fields_are_accepted() -> None:
    assert _dates("2026111T10000Z", "20261110T120000Z")[2] == "2026-11-01T10:00:00+00:00"


@pytest.mark.parametrize(
    "start_line",
    [
        "DTSTART;TZID=Europe/Paris:20261110T100000",
        "DTSTART;TZID=Europe/Paris:20260329T023000",
        "DTSTART;TZID=Europe/Paris:20261025T023000",
        "DTSTART:20261110T100000",
        "DTSTART:20260329T023000",
        "DTSTART:20261025T023000",
        "DTSTART:20261110",
        "DTSTART;VALUE=DATE:20261110",
    ],
)
def test_local_times_and_dates_are_rejected(start_line: str) -> None:
    assert _problems(start_line) == [f"événement #0 (u) : date invalide ({TOO_SHORT})"]


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("abc", INVALID),
        ("2026", TOO_SHORT),
        ("20261310T100000Z", OUT_OF_RANGE),
        ("20260230T100000Z", OUT_OF_RANGE),
        ("20261110T240000Z", OUT_OF_RANGE),
        ("20261110T106000Z", OUT_OF_RANGE),
        ("20261110T100061Z", OUT_OF_RANGE),
        ("20261110T100000Zx", TOO_LONG),
        ("20261110t100000Z", INVALID),
        ("20261110T100000z", INVALID),
        ("20261110 100000Z", INVALID),
        ("20261110T1000Z", INVALID),
        ("20261110T100000 Z", INVALID),
        ("+20261110T100000Z", INVALID),
        ("-", TOO_SHORT),
        ("+99999999999999999999", OUT_OF_RANGE),
        ("+02611106100000Z", OUT_OF_RANGE),
    ],
)
def test_invalid_value_message(value: str, reason: str) -> None:
    assert _problems(f"DTSTART:{value}") == [f"événement #0 (u) : date invalide ({reason})"]


def test_empty_value_is_both_missing_and_invalid() -> None:
    assert _problems("DTSTART:") == [
        "événement #0 (u) : champ DTSTART manquant",
        f"événement #0 (u) : date invalide ({TOO_SHORT})",
    ]


def test_end_before_start_is_rejected() -> None:
    assert _problems("DTSTART:20261110T100000Z", "DTEND:20261110T100000Z") == [
        "événement #0 (u) : fin <= début"
    ]


def test_leap_second_is_written_as_59() -> None:
    assert _dates("20161231T235900Z", "20161231T235960Z")[3] == "2016-12-31T23:59:59+00:00"


def test_summer_time_still_applies_after_2100() -> None:
    assert _dates("21010701T120000Z", "21010701T130000Z")[0] == "2101-07-01T14:00:00+02:00"


@pytest.mark.parametrize("value", ["99991231T100000Z", "+10000 0101T100000Z", "-1 0101T100000Z"])
def test_year_out_of_range_is_rejected(value: str) -> None:
    assert _problems(f"DTSTART:{value}") == [f"événement #0 (u) : date invalide ({OUT_OF_RANGE})"]
