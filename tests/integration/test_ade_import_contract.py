"""L'importeur envoie à l'API les champs que son schéma attend (learnagement#T-110)."""

import json
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "app" / "importers" / "src"))

from learnagement_scraping import ade_import, api_client

OPENAPI = json.loads((REPOSITORY_ROOT / "app" / "api" / "openapi.json").read_text(encoding="utf-8"))


def _fields(schema_name: str) -> tuple[set[str], set[str]]:
    schema = OPENAPI["components"]["schemas"][schema_name]
    return set(schema["properties"]), set(schema["required"])


def test_importer_route_and_payload_match_the_api(tmp_path: Path) -> None:
    event = {"uid": "a", "summary": "s", "dtstart": "d", "dtend": "f", "description": ""}
    (tmp_path / "now").mkdir()
    (tmp_path / "latest.json").write_text(json.dumps({"snapshot": "now"}), encoding="utf-8")
    (tmp_path / "now" / "edt.json").write_text(
        json.dumps(
            {"meta": {"filiere": "IDU", "generated_at": "d", "event_count": 1}, "events": [event]}
        ),
        encoding="utf-8",
    )

    payload = ade_import.load_snapshot(tmp_path / "latest.json")

    assert api_client.ROUTE_ADE_SESSIONS in OPENAPI["paths"]
    known, required = _fields("AdeImportPayload")
    assert required <= set(payload) <= known
    known, required = _fields("AdeSessionIn")
    assert required <= set(payload["sessions"][0]) <= known
