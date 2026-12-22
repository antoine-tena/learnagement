"""Les images de la comparaison ; matplotlib se demande à `uv run --with matplotlib`."""

import importlib
from pathlib import Path
from typing import Any

from learnagement_scraping.matching.schemas import Comparison
from learnagement_scraping.matching.sources import MatchingError, export_table

HOUR_COLUMNS = {
    "CM": "hCM",
    "TD": "hTD",
    "TP": "hTP",
    "Projet": "hPROJ",
    "Personnel": "hPersonnelle",
}
BAR_WIDTH = 0.27


def module_hour_totals(export_text: str) -> dict[str, float]:
    """Les heures de tous les modules de l'export, par type d'enseignement."""
    modules = export_table(export_text, "MAQUETTE_module")
    return {
        label: sum(float(module.get(column) or 0) for module in modules)
        for label, column in HOUR_COLUMNS.items()
    }


def _pyplot() -> Any:  # noqa: ANN401 (dépendance facultative)
    try:
        importlib.import_module("matplotlib").use("Agg")
        return importlib.import_module("matplotlib.pyplot")
    except ImportError as exc:
        raise MatchingError(
            "Images : relancer avec `uv run --with matplotlib learnagement-scraping matching …`"
        ) from exc


def _series(comparison: Comparison) -> dict[str, list[float]]:
    series = {"Maquette": [row.curriculum_hours for row in comparison.rows]}
    if comparison.teacher:
        series["Saisies par l'enseignant"] = [row.teacher_hours or 0 for row in comparison.rows]
    series["Emploi du temps"] = [row.timetable_hours for row in comparison.rows]
    return series


def _save(pyplot: Any, path: Path, title: str) -> Path:  # noqa: ANN401
    pyplot.title(title)
    pyplot.ylabel("Nombre d'heures")
    pyplot.tight_layout()
    pyplot.savefig(path)
    pyplot.close()
    return path


def write_comparison_chart(comparison: Comparison, folder: Path) -> Path:
    pyplot = _pyplot()
    pyplot.figure(figsize=(8, 5))
    labels = [row.session_type for row in comparison.rows]
    for rank, (name, hours) in enumerate(_series(comparison).items()):
        positions = [index + rank * BAR_WIDTH for index in range(len(labels))]
        pyplot.bar(positions, hours, width=BAR_WIDTH, label=name)
    pyplot.xticks([index + BAR_WIDTH for index in range(len(labels))], labels)
    pyplot.legend()
    name = f"{comparison.module_code}_{comparison.school_year}.png"
    return _save(pyplot, folder / name, f"{comparison.module_code} — {comparison.school_year}")


def write_totals_chart(export_text: str, folder: Path) -> Path:
    pyplot = _pyplot()
    pyplot.figure(figsize=(8, 5))
    totals = module_hour_totals(export_text)
    pyplot.bar(list(totals), list(totals.values()), color="skyblue")
    return _save(pyplot, folder / "module_hours.png", "Répartition des heures")
