"""Les commandes `export-teacher-data` et `erase-teacher-data`."""

from pathlib import Path

import click
import dotenv

from launcher.teacher_data.erasure import erase_teacher_data, plan_erasure
from launcher.teacher_data.export import export_teacher_data
from launcher.teacher_data.schemas import Erasure
from launcher.tools import emit_json

LIMITS_MESSAGE = (
    "Ces séances ne seront plus reliées à cette fiche aux imports suivants, même si l'agenda "
    "publie encore le nom : seuls les identifiants de la séance et de la fiche sont gardés.\n"
    "Une séance publiée ensuite avec ce nom sera reliée. Une ligne qui écrit le nom autrement "
    "(initiale, nom seul) n'est pas trouvée : l'import l'efface 30 jours après la séance."
)


def _summary(erasure: Erasure) -> str:
    teacher = erasure.teacher
    return (
        f"Fiche n° {teacher.id} ({teacher.first_name} {teacher.last_name}) : "
        f"{len(erasure.linked_session_ids)} lien(s) de séance et {len(erasure.lines)} ligne(s) "
        f"non reconnue(s) à effacer, sur {len(erasure.session_ids)} séance(s)."
    )


@click.command(
    name="export-teacher-data",
    help="Exporte en JSON les séances prévues d'un enseignant (droit d'accès RGPD)",
)
@click.argument("teacher_id", type=int)
@click.option("--output", type=click.Path(path_type=Path), default=None)
def export_teacher_data_cmd(teacher_id: int, output: Path | None) -> None:
    dotenv.load_dotenv()
    try:
        payload = export_teacher_data(teacher_id)
    except (LookupError, RuntimeError) as error:
        raise click.ClickException(str(error)) from error
    emit_json(payload, output)


@click.command(
    name="erase-teacher-data",
    help="Efface les liens et les lignes d'ADE d'un enseignant (droit à l'effacement RGPD)",
)
@click.argument("teacher_id", type=int)
def erase_teacher_data_cmd(teacher_id: int) -> None:
    dotenv.load_dotenv()
    try:
        erasure = plan_erasure(teacher_id)
        if not erasure.session_ids:
            click.echo("Rien à effacer : aucune séance ni ligne à ce nom.")
            return
        click.echo(f"{_summary(erasure)}\n{LIMITS_MESSAGE}")
        click.confirm("Confirmer l'effacement ?", abort=True)
        erase_teacher_data(erasure)
    except (LookupError, RuntimeError) as error:
        raise click.ClickException(str(error)) from error
    click.echo("Effacement fait.")
