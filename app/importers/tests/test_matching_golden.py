"""Tests de référence (golden) du rapprochement maquette, emploi du temps, base (module Rust)."""

import json
from pathlib import Path
from typing import Any

from learnagement_scraping import _rust

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _edt() -> str:
    return (FIXTURES_DIR / "golden_edt.json").read_text(encoding="utf-8")


def test_matching_maquette_and_edt() -> None:
    assert _rust.adjust_name_module("INFO732_IDU") == "INFO732"
    assert _rust.adjust_name_module("MATH501_PACY") == "MATH501"
    lessons = _rust.get_lessons_json(_edt(), "INFO732_IDU")
    assert json.loads(lessons) == [
        {"type_cours": "TD", "debut": "2026-06-15T15:00:00+02:00", "duree_minutes": 120},
        {"type_cours": "CM", "debut": "2026-11-10T09:00:00+01:00", "duree_minutes": 90},
        {"type_cours": "TP", "debut": "2026-11-12T11:00:00+01:00", "duree_minutes": 120},
    ]

    maquette = (FIXTURES_DIR / "sample_maquette.json").read_text(encoding="utf-8")
    expected_heures = {"cm": 1.5, "td": 4.0, "tp": 2.0, "contact_total": 7.5}
    compiled = json.dumps([{"module": "INFO732_IDU", "heures": expected_heures}])
    assert json.loads(_rust.get_maquette_direct_json(maquette, "INFO732_IDU")) == expected_heures
    assert json.loads(_rust.get_maquette_compiled_json(compiled, "INFO732_IDU")) == expected_heures
    assert json.loads(_rust.get_maquette_direct_json(maquette, "UNKNOWN")) is None

    assert json.loads(_rust.get_time_lessons_json(lessons)) == {
        "cm": 1.5,
        "td": 2.0,
        "tp": 2.0,
        "contact_total": 5.5,
    }


def test_matching_maq_maqprof_logic() -> None:
    export: list[dict[str, Any]] = json.loads(
        (FIXTURES_DIR / "sample_learnagement.json").read_text(encoding="utf-8")
    )
    maquette: dict[str, Any] = json.loads(
        (FIXTURES_DIR / "sample_maquette.json").read_text(encoding="utf-8")
    )

    tables = {t["name"]: t["data"] for t in export if t.get("type") == "table"}
    prof = next(r for r in tables["LNM_enseignant"] if r["id_enseignant"] == "8")
    db_module = next(r for r in tables["MAQUETTE_module"] if r["code_module"] == "INFO732")
    maq_module = next(
        m
        for p in maquette.get("parcours", [])
        for s in p.get("semestres", [])
        for u in s.get("ue", [])
        for m in u.get("modules", [])
        if m.get("code") == "INFO732_IDU"
    )
    sequences = {r["id_module_sequence"]: r for r in tables["MAQUETTE_module_sequence"]}
    sequencages = {r["id_module_sequencage"]: r for r in tables["MAQUETTE_module_sequencage"]}
    types_seance = {r["id_seance_type"]: r["type"] for r in tables["LNM_seance_type"]}

    heures_prof = {"CM": 0.0, "TD": 0.0, "TP": 0.0}
    for session in tables["CLASS_session"]:
        if session.get("id_enseignant") != "8":
            continue
        seq = sequences.get(session.get("id_module_sequence"))
        if seq is None:
            continue
        seqg = sequencages.get(seq.get("id_module_sequencage"))
        if seqg is None or seqg.get("id_module") != db_module["id_module"]:
            continue
        tc = types_seance.get(seqg.get("id_seance_type"))
        if tc in heures_prof:
            heures_prof[tc] += float(seqg["duree_h"])

    assert prof["nom"] == "Vignand"
    assert maq_module["heures"] == {"cm": 1.5, "td": 4.0, "tp": 2.0, "contact_total": 7.5}
    assert heures_prof == {"CM": 1.5, "TD": 4.0, "TP": 0.0}

    rust_res = json.loads(
        _rust.compute_prof_hours_json(
            (FIXTURES_DIR / "sample_learnagement.json").read_text(encoding="utf-8"),
            (FIXTURES_DIR / "sample_maquette.json").read_text(encoding="utf-8"),
            "8",
            "INFO732",
            "INFO732_IDU",
        )
    )
    assert rust_res["prof_nom"] == "Vignand"
    assert rust_res["heures_maquette"] == maq_module["heures"]
    assert rust_res["heures_prof"] == heures_prof
