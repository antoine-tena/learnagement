"""Construction de réponses Excel (XLSX) pour les exports mobilité."""

import io
from collections.abc import Sequence
from typing import Any

import openpyxl  # type: ignore[import-untyped]
from fastapi.responses import StreamingResponse

from core.clock import export_filename

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def build_excel_response(
    sheet_title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    filename_prefix: str,
) -> StreamingResponse:
    """Crée un classeur Excel en mémoire et retourne une réponse HTTP téléchargeable."""
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    assert worksheet is not None
    worksheet.title = sheet_title
    worksheet.append(list(headers))
    for row in rows:
        worksheet.append(list(row))

    stream = io.BytesIO()
    workbook.save(stream)
    stream.seek(0)

    filename = export_filename(filename_prefix)
    response_headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(stream, media_type=XLSX_MEDIA_TYPE, headers=response_headers)
