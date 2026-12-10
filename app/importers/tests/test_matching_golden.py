"""Tests de référence (golden) pour matching_26_27 avant et après portage Rust."""

import importlib.util
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
MATCHING_DIR = Path(__file__).resolve().parents[1] / "scripts" / "matching_26_27"


def _load_module(name: str, path: Path) -> Any:  # noqa: ANN401
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_matching_maquette_and_edt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    edt_dir = tmp_path / "snapshots" / "IDU" / "2026-11-03T2014Z"
    edt_dir.mkdir(parents=True)
    shutil.copy(FIXTURES_DIR / "golden_edt.json", edt_dir / "edt.json")

    scrapped_dir = tmp_path / "scrapped_data"
    scrapped_dir.mkdir()
    shutil.copy(FIXTURES_DIR / "sample_maquette.json", scrapped_dir / "idu_maquette.json")
    (scrapped_dir / "h_maquette.json").write_text(
        json.dumps(
            [
                {
                    "module": "INFO732_IDU",
                    "heures": {"cm": 1.5, "td": 4.0, "tp": 2.0, "contact_total": 7.5},
                }
            ]
        ),
        encoding="utf-8",
    )

    if str(MATCHING_DIR) not in sys.path:
        sys.path.insert(0, str(MATCHING_DIR))

    orig_glob = Path.glob

    def _fake_glob(self: Path, pattern: str) -> list[Path]:
        if self.name == "IDU" and pattern == "*/edt.json":
            return [edt_dir / "edt.json"]
        return list(orig_glob(self, pattern))

    monkeypatch.setattr(Path, "glob", _fake_glob)
    get_lessons_mod = _load_module("test_get_lessons", MATCHING_DIR / "get_lessons.py")
    monkeypatch.undo()

    assert get_lessons_mod.adjust_name_module("INFO732_IDU") == "INFO732"
    assert get_lessons_mod.adjust_name_module("MATH501_PACY") == "MATH501"
    lessons = get_lessons_mod.get_lessons("INFO732_IDU")
    assert lessons == [
        {"type_cours": "TD", "debut": "2026-06-15T15:00:00+02:00", "duree_minutes": 120},
        {"type_cours": "CM", "debut": "2026-11-10T09:00:00+01:00", "duree_minutes": 90},
        {"type_cours": "TP", "debut": "2026-11-12T11:00:00+01:00", "duree_minutes": 120},
    ]

    get_maq_mod = _load_module("test_get_maquette", MATCHING_DIR / "get_maquette.py")
    get_maq_mod.path_maq_json = scrapped_dir / "idu_maquette.json"
    get_maq_mod.path_h_json = scrapped_dir / "h_maquette.json"

    expected_heures = {"cm": 1.5, "td": 4.0, "tp": 2.0, "contact_total": 7.5}
    assert get_maq_mod.get_maquette_verDirect("INFO732_IDU") == expected_heures
    assert get_maq_mod.get_maquette_verCompiled("INFO732_IDU") == expected_heures
    assert get_maq_mod.get_maquette_verDirect("UNKNOWN") is None

    # Injecter dans sys.modules pour matching_maquette_EDT
    sys.modules["get_lessons"] = get_lessons_mod
    sys.modules["get_maquette"] = get_maq_mod
    matching_edt_mod = _load_module("test_matching_edt", MATCHING_DIR / "matching_maquette_EDT.py")
    assert matching_edt_mod.get_time_lessons("INFO732_IDU") == {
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

    import learnagement_scraping._rust as _rust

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
