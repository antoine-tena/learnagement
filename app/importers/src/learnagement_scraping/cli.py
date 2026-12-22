"""La commande `learnagement-scraping` : un import par sous-commande."""

import csv
import json
import os
from dataclasses import asdict
from pathlib import Path

import click
from dotenv import load_dotenv
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

from learnagement_scraping import api_client, browser, ical_sync, parsers
from learnagement_scraping.ade_cli import ade_import_cmd
from learnagement_scraping.matching.cli import matching_cmd

PROGRAMS_TITLE = "Accéder aux programmes"
DIRECTORY_TITLE = "Accéder au Trombinoscope"
TEACHERS_PATH = "/intranet/personnels-enseignants.html"
PERSONAL_SPACE_PATH = "/intranet/pages-speciales/espace-etudiants/espace-personnel.html"
CAS_URL = "https://cas-uds.grenet.fr/login"
GRADES_URL = "https://rvn.grenet.fr/uds/"
PROFILE_LOGIN_URL = "https://intranet.univ-smb.fr/"
PROFILE_URL = "https://monprofil.univ-smb.fr/profil/fr/"


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    click.echo(f"Écrit : {path}")


def _write_csv(path: Path, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows(rows)
    click.echo(f"Écrit : {path}")


def _open_programs(driver: WebDriver, credentials: browser.Credentials) -> None:
    browser.sign_in_intranet(driver, credentials)
    path = parsers.link_by_title(driver.page_source, PROGRAMS_TITLE)
    if path is None:
        raise click.ClickException("Lien vers les programmes introuvable.")
    driver.get(f"{parsers.SITE_URL}{path}")


def _read_options(select_id: str, *, headless: bool) -> list[str]:
    credentials = browser.ask_credentials()
    with browser.open_browser(headless=headless) as driver:
        _open_programs(driver, credentials)
        return parsers.select_options(driver.page_source, select_id)


@click.group()
@click.option("--headless", is_flag=True, help="Ne pas afficher le navigateur.")
@click.option(
    "--out",
    type=click.Path(file_okay=False, path_type=Path),
    default=Path("out"),
    show_default=True,
    help="Dossier des fichiers produits (données personnelles : jamais dans git).",
)
@click.pass_context
def cli(context: click.Context, headless: bool, out: Path) -> None:
    """Importe des données depuis l'intranet de Polytech et les services de l'USMB."""
    load_dotenv()
    context.obj = {"headless": headless, "out": out}


def _api_client() -> api_client.ApiClient:
    try:
        return api_client.from_env()
    except api_client.ApiImportError as exc:
        raise click.ClickException(str(exc)) from exc


@cli.command()
@click.pass_obj
def disciplines(options: dict[str, object]) -> None:
    """Enregistre les disciplines via l'API."""
    names = _read_options("discipline", headless=bool(options["headless"]))
    try:
        count = _api_client().save_disciplines(names)
    except api_client.ApiImportError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"{count} disciplines enregistrées.")


@cli.command()
@click.pass_obj
def semestres(options: dict[str, object]) -> None:
    """Enregistre les semestres via l'API."""
    labels = _read_options("semestre", headless=bool(options["headless"]))
    try:
        count = _api_client().save_semesters(labels)
    except (api_client.ApiImportError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"{count} semestres enregistrés.")


@cli.command()
@click.pass_obj
def enseignants(options: dict[str, object]) -> None:
    """Crée les enseignants de l'annuaire via l'API."""
    credentials = browser.ask_credentials()
    with browser.open_browser(headless=bool(options["headless"])) as driver:
        browser.sign_in_intranet(driver, credentials)
        found = browser.walk_pages(driver, TEACHERS_PATH, parsers.teachers)
    try:
        count = _api_client().save_teachers(
            [(teacher.prenom, teacher.nom, teacher.mail) for teacher in found],
        )
    except api_client.ApiImportError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"{count} enseignants enregistrés.")


@cli.command()
@click.pass_obj
def etudiants(options: dict[str, object]) -> None:
    """Exporte le trombinoscope en CSV et en JSON."""
    out = options["out"]
    assert isinstance(out, Path)
    credentials = browser.ask_credentials()
    with browser.open_browser(headless=bool(options["headless"])) as driver:
        browser.sign_in_intranet(driver, credentials)
        path = parsers.link_by_title(driver.page_source, DIRECTORY_TITLE)
        if path is None:
            raise click.ClickException("Lien vers le trombinoscope introuvable.")
        found = browser.walk_pages(driver, path, parsers.students)
    _write_csv(
        out / "etudiants.csv",
        [[item.annee, item.filiere, item.nom, item.prenom] for item in found],
    )
    _write_json(out / "etudiants.json", [asdict(item) for item in found])


@cli.command()
@click.option("--promotion", default="2021-2025", show_default=True)
@click.option("--filiere", default="idu_4", show_default=True)
@click.pass_obj
def modules(options: dict[str, object], promotion: str, filiere: str) -> None:
    """Exporte les fiches des modules et met à jour leurs volumes horaires via l'API."""
    out = options["out"]
    assert isinstance(out, Path)
    credentials = browser.ask_credentials()
    details: dict[str, dict[str, str]] = {}
    with browser.open_browser(headless=bool(options["headless"])) as driver:
        _open_programs(driver, credentials)
        driver.find_element(By.ID, promotion).click()
        driver.find_element(By.ID, filiere).click()
        driver.find_element(By.NAME, "tx_savfilters_default[submit]").submit()
        for link in parsers.module_links(driver.page_source):
            driver.get(link.url)
            details[link.code] = {
                "Matiere": link.nom,
                **parsers.module_details(driver.page_source),
            }
    _write_json(out / "modules.json", details)
    try:
        _api_client().save_modules_hours(details)
    except api_client.ApiImportError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"{len(details)} modules traités.")


@cli.command()
@click.pass_obj
def profil(options: dict[str, object]) -> None:
    """Exporte le nom, le prénom et la date de naissance de l'étudiant connecté."""
    out = options["out"]
    assert isinstance(out, Path)
    credentials = browser.ask_credentials()
    with browser.open_browser(headless=bool(options["headless"])) as driver:
        browser.sign_in_cas(driver, PROFILE_LOGIN_URL, credentials)
        driver.get(f"{PROFILE_URL}{credentials.login}")
        found = parsers.profile(driver.page_source)
    if found is None:
        raise click.ClickException("Informations du profil introuvables.")
    _write_json(out / "profil.json", asdict(found))


@cli.command()
@click.pass_obj
def notes(options: dict[str, object]) -> None:
    """Exporte le relevé de notes de l'étudiant connecté."""
    out = options["out"]
    assert isinstance(out, Path)
    credentials = browser.ask_credentials()
    with browser.open_browser(headless=bool(options["headless"])) as driver:
        browser.sign_in_cas(driver, CAS_URL, credentials)
        driver.get(GRADES_URL)
        found = parsers.grades(driver.page_source)
    _write_json(out / "notes.json", found)


@cli.command()
@click.pass_obj
def stages(options: dict[str, object]) -> None:
    """Exporte les polypoints et les stages de l'étudiant connecté."""
    out = options["out"]
    assert isinstance(out, Path)
    credentials = browser.ask_credentials()
    with browser.open_browser(headless=bool(options["headless"])) as driver:
        browser.sign_in_intranet(driver, credentials)
        driver.get(f"{parsers.SITE_URL}{PERSONAL_SPACE_PATH}")
        html = driver.page_source
    _write_json(
        out / "stages.json",
        {
            "polypoints": [asdict(item) for item in parsers.polypoints(html)],
            "stages": [asdict(item) for item in parsers.internships(html)],
        },
    )


@cli.command("ical-sync")
@click.option(
    "--links-file",
    type=click.Path(dir_okay=False, path_type=Path),
    envvar="ADE_ICAL_LINKS_FILE",
    required=True,
    help="Fichier JSON hors-dépôt {filiere: url_ical} (contient des jetons secrets).",
)
@click.option(
    "--snapshots-dir",
    type=click.Path(file_okay=False, path_type=Path),
    envvar="ADE_ICAL_SNAPSHOTS_DIR",
    default=Path("snapshots"),
    show_default=True,
    help="Dossier racine des instantanés JSON versionnés.",
)
@click.option(
    "--alert-url",
    envvar="ADE_ICAL_ALERT_URL",
    default="",
    help="URL d'alerte POST en cas de lien mort ou vide (défaut : BACKUP_ALERT_URL).",
)
def ical_sync_cmd(links_file: Path, snapshots_dir: Path, alert_url: str) -> None:
    """Relit les liens iCal ADE par filière et enregistre un instantané par changement."""
    effective_alert = alert_url or os.environ.get("BACKUP_ALERT_URL", "")
    try:
        report = ical_sync.sync_all(links_file, snapshots_dir, alert_url=effective_alert)
    except ical_sync.IcalSyncError as exc:
        msg = ical_sync.redact_secrets(str(exc))
        ical_sync.send_alert(effective_alert, f"synchronisation ADE iCal impossible ({msg})")
        raise click.ClickException(msg) from exc

    for result in report.results:
        if result.status == "updated":
            click.echo(f"{result.filiere} : nouvel instantané ({result.event_count} événements)")
        elif result.status == "unchanged":
            click.echo(f"{result.filiere} : inchangé ({result.event_count} événements)")
        else:
            click.echo(f"{result.filiere} : ÉCHEC ({result.error})", err=True)

    if report.has_errors:
        raise click.ClickException("Au moins une filière iCal est en échec.")


cli.add_command(ade_import_cmd)
cli.add_command(matching_cmd)
