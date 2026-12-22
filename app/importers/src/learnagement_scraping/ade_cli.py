"""La commande `ade-import` : les séances des instantanés vont en base, par l'API."""

from pathlib import Path

import click

from learnagement_scraping import ade_import, api_client

SUMMARY_LINE = (
    "{calendar} : {imported} séances, {created} créées, {updated} modifiées "
    "({moved} déplacées), {cancelled} annulées, {unrecognized_sessions} avec une part non reconnue"
)


def _import_calendar(client: api_client.ApiClient, pointer: Path, allow_mass: bool) -> None:
    snapshot = ade_import.load_snapshot(pointer)
    snapshot["allow_mass_cancellation"] = allow_mass
    counts = client.save_planned_sessions(snapshot)
    click.echo(SUMMARY_LINE.format(calendar=snapshot["calendar"], **counts))
    if held := counts["cancellations_held"]:
        click.echo(
            f"{snapshot['calendar']} : {held} séances absentes non annulées (instantané "
            "peut-être partiel ; vérifier puis relancer avec --allow-mass-cancellation)",
            err=True,
        )


@click.command("ade-import")
@click.option(
    "--snapshots-dir",
    type=click.Path(file_okay=False, path_type=Path),
    envvar="ADE_ICAL_SNAPSHOTS_DIR",
    default=Path("snapshots"),
    show_default=True,
    help="Dossier des instantanés écrits par `ical-sync`.",
)
@click.option(
    "--allow-mass-cancellation",
    is_flag=True,
    help="Annuler même si l'instantané retire plus de la moitié des séances à venir.",
)
def ade_import_cmd(snapshots_dir: Path, allow_mass_cancellation: bool) -> None:
    """Envoie à l'API le dernier instantané de chaque agenda ADE."""
    pointers = ade_import.latest_pointers(snapshots_dir)
    if not pointers:
        raise click.ClickException(f"Aucun instantané dans {snapshots_dir}.")
    try:
        client = api_client.from_env()
    except api_client.ApiImportError as exc:
        raise click.ClickException(str(exc)) from exc
    failed = 0
    for pointer in pointers:
        try:
            _import_calendar(client, pointer, allow_mass_cancellation)
        except (ade_import.SnapshotError, api_client.ApiImportError) as exc:
            click.echo(f"{pointer.parent.name} : ÉCHEC ({exc})", err=True)
            failed += 1
    if failed:
        raise click.ClickException(f"{failed} agenda(s) non importé(s).")
