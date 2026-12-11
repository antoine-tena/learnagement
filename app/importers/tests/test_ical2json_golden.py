"""Tests de référence (golden) pour ical2json_lib avant et après portage Rust."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ical2json_lib  # type: ignore[import-not-found]  # noqa: E402

DEFAULT_REFS = ical2json_lib.DEFAULT_REFS
ErreurImport = ical2json_lib.ErreurImport
analyser = ical2json_lib.analyser
construire_json = ical2json_lib.construire_json
decode_uid = ical2json_lib.decode_uid
decoder = ical2json_lib.decoder
horodatage = ical2json_lib.horodatage
norm = ical2json_lib.norm
parse_description = ical2json_lib.parse_description
parse_group = ical2json_lib.parse_group
parse_rooms = ical2json_lib.parse_rooms
parse_vevents = ical2json_lib.parse_vevents
unescape = ical2json_lib.unescape
unfold = ical2json_lib.unfold
valider_ics = ical2json_lib.valider_ics


def test_golden_sample_idu_full_output() -> None:
    data = (FIXTURES_DIR / "sample_idu.ics").read_bytes()
    expected: dict[str, Any] = json.loads(
        (FIXTURES_DIR / "golden_edt.json").read_text(encoding="utf-8")
    )

    raw, events, filiere, hors = analyser(decoder(data), DEFAULT_REFS, None, 0)
    horo = horodatage(raw)
    actual = construire_json(events, filiere, hors, data, "sample_idu.ics", horo, DEFAULT_REFS)
    actual["meta"]["genere_le"] = "FROZEN"
    actual_roundtrip = json.loads(json.dumps(actual, ensure_ascii=False))

    assert actual_roundtrip == expected


def test_ical_primitives() -> None:
    assert unfold("A\r\n B\n\tC") == "ABC"
    assert unescape(r"a\,b\;c\\d\ne\Nf") == "a,b;c\\d\ne\nf"
    assert norm("  VIGNAND   SYLVIE (provisoire) ") == "vignand sylvie"
    assert decode_uid("ADE605361766f6965323032362d323032372d31323735392d302d35") == (
        12759,
        [0, 5],
    )
    assert decode_uid("BAD-UID") == (None, None)
    assert decode_uid("ADE60abc") == (None, None)


def test_parse_rooms_and_group() -> None:
    known = {norm("A-B120")}
    rooms = parse_rooms(r"A-B120 (150pl.),Distanciel\, Teams", known)
    assert rooms == [
        {
            "nom": "A-B120",
            "capacite": 150,
            "batiment": "A",
            "salle": "B120",
            "distanciel": False,
            "connue": True,
        },
        {
            "nom": "Distanciel, Teams",
            "capacite": None,
            "batiment": None,
            "salle": None,
            "distanciel": True,
            "connue": False,
        },
    ]
    grp = parse_group("MECA-FISE-4-G1", {"MECA"}, {"FISE", "FISA"})
    assert grp == {
        "nom": "MECA-FISE-4-G1",
        "connu": True,
        "filiere": "MECA",
        "filiere_connue": True,
        "statut": "FISE",
        "annee": 4,
        "sous_groupe": "G1",
    }


def test_parse_description_edge_cases() -> None:
    raw = r"Cours (TD)\nIDU-4-A1\n123\n(Exporté le: 01/01/2026)\,Mod\,UE1\,Extra"
    desc = parse_description(raw, DEFAULT_REFS)
    assert desc["titre"] == "Cours"
    assert desc["type_cours"] == "TD"
    assert desc["type_connu"] is True
    assert desc["ressources"] == ["123"]
    assert desc["export_le"] == "01/01/2026"
    assert desc["nom_module"] is None
    assert desc["code_ue"] == "Mod"
    assert desc["extra"] == "UE1"


def test_valider_ics_errors() -> None:
    with pytest.raises(ErreurImport, match="BEGIN/END:VCALENDAR"):
        valider_ics("<html>erreur</html>")
    with pytest.raises(ErreurImport, match="aucun événement"):
        valider_ics("BEGIN:VCALENDAR\nEND:VCALENDAR")
    bad_ev = (
        "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:1\nSUMMARY:X\n"
        "DTSTART:20261110T100000Z\nDTEND:20261110T090000Z\nEND:VEVENT\nEND:VCALENDAR"
    )
    with pytest.raises(ErreurImport, match="problème"):
        valider_ics(bad_ev)
    assert len(parse_vevents(bad_ev)) == 1


def test_tolerance_and_cli_fetch_reparse(tmp_path: Path) -> None:
    ics_path = FIXTURES_DIR / "sample_idu.ics"
    racine = tmp_path / "snapshots"
    cli = SCRIPTS_DIR / "ical2json.py"

    res = subprocess.run(
        [sys.executable, str(cli), "--racine", str(racine), "fetch", str(ics_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    edt_json = racine / "IDU" / "2026-11-03T2014Z" / "edt.json"
    assert edt_json.exists()

    res_reparse = subprocess.run(
        [sys.executable, str(cli), "--racine", str(racine), "reparse", "--force"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_reparse.returncode == 0, res_reparse.stderr
    assert "1 reparsé(s)" in res_reparse.stdout
