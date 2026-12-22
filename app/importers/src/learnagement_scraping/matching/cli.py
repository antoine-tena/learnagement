"""La commande `matching` : un module, une année scolaire, ses écarts."""

from pathlib import Path

import click

from learnagement_scraping.matching.charts import write_comparison_chart, write_totals_chart
from learnagement_scraping.matching.gaps import compare
from learnagement_scraping.matching.output import to_csv, to_json
from learnagement_scraping.matching.schemas import Comparison, Request
from learnagement_scraping.matching.school_year import is_school_year
from learnagement_scraping.matching.sources import MatchingError, read_text

FILE_PATH = click.Path(dir_okay=False, path_type=Path)
FOLDER_PATH = click.Path(file_okay=False, path_type=Path)


def _school_year(context: click.Context, parameter: click.Parameter, value: str) -> str:
    if not is_school_year(value):
        raise click.BadParameter("attendu : 2026-2027, deux années consécutives")
    return value


def _request(options: dict[str, object]) -> Request:
    """Les fichiers aux places des scripts d'origine, sauf indication contraire."""
    data_dir = Path(str(options["data_dir"]))
    snapshots = data_dir / "snapshots" / str(options["filiere"])
    edt = options["edt"]
    return Request(
        school_year=str(options["year"]),
        module_code=str(options["module"]),
        maquette_path=Path(
            str(options["maquette"] or data_dir / "scrapped_data/idu_maquette.json")
        ),
        export_path=Path(str(options["export"] or data_dir / "scrapped_data/learnagement.json")),
        edt_paths=[Path(str(edt))] if edt else list(snapshots.glob("*/edt.json")),
        teacher_id=None if options["teacher"] is None else str(options["teacher"]),
        db_module_code=None if options["db_module"] is None else str(options["db_module"]),
    )


def _write_images(comparison: Comparison, request: Request, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    images = [write_comparison_chart(comparison, folder)]
    if request.export_path.is_file():
        images.append(write_totals_chart(read_text(request.export_path), folder))
    for image in images:
        click.echo(f"Écrit : {image}", err=True)


@click.command("matching")
@click.option("--year", required=True, callback=_school_year, help="Année scolaire : 2026-2027.")
@click.option("--module", required=True, help="Code de la maquette : INFO732_IDU.")
@click.option("--teacher", help="Numéro de l'enseignant : compare aussi ses heures saisies.")
@click.option("--data-dir", type=FOLDER_PATH, default=Path("."), show_default=True)
@click.option("--filiere", default="IDU", show_default=True, help="Dossier des instantanés.")
@click.option("--maquette", type=FILE_PATH, help="Sortie de scrape_maquette.py.")
@click.option("--export", type=FILE_PATH, help="Export JSON de la base (phpMyAdmin).")
@click.option("--edt", type=FILE_PATH, help="Un edt.json de ical2json.py.")
@click.option("--db-module", help="Code du module dans la base, s'il diffère.")
@click.option("--format", "output_format", type=click.Choice(["json", "csv"]), default="json")
@click.option("--out", type=FILE_PATH, help="Fichier de sortie (sinon à l'écran).")
@click.option("--images", type=FOLDER_PATH, help="Dossier des graphiques (matplotlib).")
def matching_cmd(
    output_format: str, out: Path | None, images: Path | None, **options: object
) -> None:
    """Compare la maquette, les heures saisies et l'emploi du temps d'un module."""
    try:
        request = _request(options)
        comparison = compare(request)
        if images:
            _write_images(comparison, request, images)
    except MatchingError as exc:
        raise click.ClickException(str(exc)) from exc
    text = {"json": to_json, "csv": to_csv}[output_format](comparison)
    if out is None:
        click.echo(text, nl=False)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    click.echo(f"Écrit : {out}", err=True)
