"""La comparaison en JSON ou en CSV."""

import csv
import io
import json
from dataclasses import asdict, fields

from learnagement_scraping.matching.schemas import Comparison, GapRow


def to_json(comparison: Comparison) -> str:
    return json.dumps(asdict(comparison), ensure_ascii=False, indent=2) + "\n"


def to_csv(comparison: Comparison) -> str:
    """Une ligne par type de séance ; une cellule vide quand aucun enseignant n'est demandé."""
    context = {
        "school_year": comparison.school_year,
        "module_code": comparison.module_code,
        "teacher_id": comparison.teacher.id if comparison.teacher else None,
    }
    buffer = io.StringIO()
    columns = [*context, *(field.name for field in fields(GapRow))]
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows({**context, **asdict(row)} for row in comparison.rows)
    return buffer.getvalue()
