"""La commande `matching` donne les écarts des scripts d'origine (learnagement#T-198).

Valeurs relevées en lançant `matching_26_27/` sur les mêmes fichiers fictifs, avant leur retrait.
"""

import csv
import importlib.util
import io
import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from learnagement_scraping.cli import cli
from learnagement_scraping.matching.charts import module_hour_totals
from learnagement_scraping.matching.school_year import event_school_year

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
EXPECTED_ROWS = [
    ("CM", 1.5, 1.5, 0.0, 1.5, 0.0),
    ("TD", 4.0, 4.0, 0.0, 2.0, -2.0),
    ("TP", 2.0, 0.0, -2.0, 2.0, 0.0),
]
COLUMNS = (
    "session_type",
    "curriculum_hours",
    "teacher_hours",
    "teacher_gap_hours",
    "timetable_hours",
    "timetable_gap_hours",
)
# « Savoie2027-2028-1-0-0 » : une séance de l'année suivante.
NEXT_YEAR_UID = "ADE60" + b"Savoie2027-2028-1-0-0".hex()


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    """Les fichiers fictifs aux places que les scripts lisaient."""
    scrapped = tmp_path / "scrapped_data"
    snapshot = tmp_path / "snapshots" / "IDU" / "2026-11-03T2014Z"
    scrapped.mkdir()
    snapshot.mkdir(parents=True)
    shutil.copy(FIXTURES_DIR / "sample_maquette.json", scrapped / "idu_maquette.json")
    shutil.copy(FIXTURES_DIR / "sample_learnagement.json", scrapped / "learnagement.json")
    shutil.copy(FIXTURES_DIR / "golden_edt.json", snapshot / "edt.json")
    return tmp_path


def _run(data_dir: Path, *arguments: str, year: str = "2026-2027") -> Result:
    options = ["matching", "--year", year, "--module", "INFO732_IDU", "--data-dir", str(data_dir)]
    return CliRunner().invoke(cli, [*options, *arguments])


def test_same_gaps_as_the_scripts_for_2026_2027(data_dir: Path) -> None:
    result = _run(data_dir, "--teacher", "8")

    assert result.exit_code == 0, result.output
    found = json.loads(result.output)
    assert [tuple(row[column] for column in COLUMNS) for row in found["rows"]] == EXPECTED_ROWS
    assert found["teacher"] == {"id": "8", "first_name": "Sylvie", "last_name": "Vignand"}
    assert (found["school_year"], found["module_code"]) == ("2026-2027", "INFO732_IDU")
    assert found["other_timetable_hours"] == 0


def test_csv_without_a_teacher(data_dir: Path) -> None:
    result = _run(data_dir, "--format", "csv")

    rows = list(csv.DictReader(io.StringIO(result.output)))
    assert [(row["session_type"], row["timetable_gap_hours"]) for row in rows] == [
        ("CM", "0.0"),
        ("TD", "-2.0"),
        ("TP", "0.0"),
    ]
    assert rows[0]["teacher_hours"] == ""


def test_another_year_reads_its_own_sessions(data_dir: Path) -> None:
    snapshot = data_dir / "snapshots" / "IDU" / "2027-09-10T0800Z"
    snapshot.mkdir()
    events = json.loads((FIXTURES_DIR / "golden_edt.json").read_text(encoding="utf-8"))
    cm = next(event for event in events["evenements"] if event["type_cours"] == "CM")
    cm |= {"uid": NEXT_YEAR_UID, "debut": "2027-09-14T08:00:00+02:00", "duree_minutes": 180}
    (snapshot / "edt.json").write_text(json.dumps({"evenements": [cm]}), encoding="utf-8")

    next_year = json.loads(_run(data_dir, year="2027-2028").output)
    this_year = json.loads(_run(data_dir).output)

    assert [row["timetable_hours"] for row in next_year["rows"]] == [3.0, 0.0, 0.0]
    assert [row["timetable_hours"] for row in this_year["rows"]] == [1.5, 2.0, 2.0]


@pytest.mark.parametrize(
    ("arguments", "year", "message"),
    [
        ((), "2030-2031", "Aucune séance de l'année 2030-2031"),
        ((), "2026", "deux années consécutives"),
        (("--teacher", "999"), "2026-2027", "introuvable"),
        (("--maquette", "absent.json"), "2026-2027", "Fichier illisible"),
    ],
)
def test_missing_input_is_said(
    data_dir: Path, arguments: tuple[str, ...], year: str, message: str
) -> None:
    result = _run(data_dir, *arguments, year=year)

    assert result.exit_code != 0
    assert message in result.output


@pytest.mark.parametrize(
    ("uid", "start", "school_year"),
    [
        ("sans-projet", "2026-09-01T00:30:00+02:00", "2026-2027"),
        ("sans-projet", "2026-08-31T23:30:00+02:00", "2025-2026"),
        (NEXT_YEAR_UID, "2027-06-15T08:00:00+02:00", "2027-2028"),
    ],
)
def test_school_year_of_an_event(uid: str, start: str, school_year: str) -> None:
    assert event_school_year({"uid": uid, "debut": start}) == school_year


def test_totals_of_the_bar_chart() -> None:
    export = (FIXTURES_DIR / "sample_learnagement.json").read_text(encoding="utf-8")

    assert module_hour_totals(export) == {
        "CM": 11.5,
        "TD": 14.0,
        "TP": 12.0,
        "Projet": 0,
        "Personnel": 0,
    }


@pytest.mark.skipif(
    importlib.util.find_spec("matplotlib") is None, reason="matplotlib n'est pas installé"
)
def test_images_come_with_the_machine_readable_output(data_dir: Path, tmp_path: Path) -> None:
    result = _run(data_dir, "--teacher", "8", "--images", str(tmp_path / "visus"))

    assert result.exit_code == 0, result.output
    assert sorted(path.name for path in (tmp_path / "visus").iterdir()) == [
        "INFO732_IDU_2026-2027.png",
        "module_hours.png",
    ]
