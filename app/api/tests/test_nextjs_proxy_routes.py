"""Vérifie que chaque appel proxy de Next.js cible une route réelle dans `openapi.json`."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.dependencies import get_current_active_user
from domains import maquette_module
from models.request import SQLRequest
from models.user import User

REPO_ROOT = Path(__file__).resolve().parents[3]
NEXTJS_APP_DIR = REPO_ROOT / "lab" / "javascript" / "nextjs" / "app"
OPENAPI_PATH = REPO_ROOT / "app" / "api" / "openapi.json"

# Capture `axios.<method>(<arg1>, ...)` y compris les appels `.toString()` dans la concaténation
AXIOS_PROXY_RE = re.compile(
    r"axios\.(get|post|put|patch|delete)\(\s*(.+?)(?:,|\)\s*(?:;|\.|then|\n|$))",
    re.MULTILINE,
)


def _normalize_proxy_expression(expr: str) -> str | None:
    """Extrait le chemin `/api/proxy/...` et remplace les segments dynamiques par `{}`."""
    if "/api/proxy/" not in expr:
        return None
    # Concaténation de chaînes : `"/api/proxy/a/" + x + "/b"` -> `"/api/proxy/a/{}/b"`
    parts: list[str] = []
    for token in re.split(r"\s*\+\s*", expr.strip()):
        if (token.startswith('"') and token.endswith('"')) or (
            token.startswith("'") and token.endswith("'")
        ):
            parts.append(token[1:-1])
        elif token.startswith("`") and token.endswith("`"):
            parts.append(re.sub(r"\$\{[^}]+\}", "{}", token[1:-1]))
        else:
            parts.append("{}")
    joined = "".join(parts)
    if not joined.startswith("/api/proxy/"):
        return None
    path = "/" + joined.removeprefix("/api/proxy/").split("?", 1)[0]
    return path


def _openapi_pattern(openapi_path: str) -> re.Pattern[str]:
    escaped = re.sub(r"\{[^}]+\}", r"[^/]+", openapi_path)
    return re.compile(f"^{escaped}$")


def _extract_nextjs_proxy_calls() -> list[tuple[Path, str, str]]:
    calls: list[tuple[Path, str, str]] = []
    for ts_file in sorted(NEXTJS_APP_DIR.rglob("*.ts*")):
        if "node_modules" in ts_file.parts or ".next" in ts_file.parts:
            continue
        content = ts_file.read_text(encoding="utf-8")
        for match in AXIOS_PROXY_RE.finditer(content):
            method = match.group(1).lower()
            normalized = _normalize_proxy_expression(match.group(2))
            if normalized is not None:
                calls.append((ts_file.relative_to(REPO_ROOT), method, normalized))
    return calls


def test_every_nextjs_proxy_call_matches_openapi_route() -> None:
    openapi = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
    paths: dict[str, dict[str, Any]] = openapi["paths"]
    compiled = [(path, _openapi_pattern(path), methods) for path, methods in paths.items()]

    calls = _extract_nextjs_proxy_calls()
    assert calls, "Aucun appel /api/proxy/ détecté dans lab/javascript/nextjs/app"

    unmatched: list[str] = []
    for rel_path, method, proxy_path in calls:
        sample = proxy_path.replace("{}", "1")
        matched = [
            (oa_path, oa_methods) for oa_path, regex, oa_methods in compiled if regex.match(sample)
        ]
        if not matched:
            unmatched.append(f"{rel_path}: {method.upper()} {proxy_path} (aucune route OpenAPI)")
        elif not any(method in oa_methods for _, oa_methods in matched):
            unmatched.append(
                f"{rel_path}: {method.upper()} {proxy_path} "
                f"(méthode absente de {[p for p, _ in matched]})"
            )

    assert not unmatched, "Appels Next.js sans route OpenAPI correspondante :\n" + "\n".join(
        unmatched
    )


def test_get_module_sequences_returns_sequences(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = [
        {
            "id_sequence": 1,
            "numero_ordre": 1,
            "commentaire": None,
            "nombre": 4,
            "duree_h": 1.5,
            "code_module": "INFO401",
            "type": "CM",
        }
    ]
    captured: dict[str, Any] = {}

    def fake_db_request(_user: User, sql_request: SQLRequest) -> list[dict[str, Any]]:
        captured["params"] = sql_request.params
        captured["allowed"] = sql_request.allowedRolesRequester
        return expected

    monkeypatch.setattr(maquette_module, "db_request", fake_db_request)
    monkeypatch.setattr(maquette_module.sequencing_read, "db_request", fake_db_request)

    app = FastAPI()
    app.include_router(maquette_module.router)
    app.dependency_overrides[get_current_active_user] = lambda: User(
        id=1,
        prenom="Jean",
        nom="Dupont",
        main_role="enseignant",
        roles=["connected_user"],
        ExplicitSecondaryK="u1",
    )

    client = TestClient(app)
    resp = client.get("/modules/42/sequences")
    assert resp.status_code == 200
    assert resp.json() == expected
    assert captured["params"] == {"id_module": 42}
    assert captured["allowed"] == ["connected_user"]
