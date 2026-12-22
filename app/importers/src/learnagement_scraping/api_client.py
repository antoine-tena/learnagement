"""Client HTTP vers les routes d'import de l'API (remplace les écritures SQL directes)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass

API_URL_ENV = "LEARNAGEMENT_API_URL"
API_TOKEN_ENV = "LEARNAGEMENT_API_TOKEN"
DEFAULT_TIMEOUT_SECONDS = 30.0
HTTP_OK_MIN = 200
HTTP_OK_MAX = 299

ROUTE_DISCIPLINES = "/import/scraping/disciplines"
ROUTE_SEMESTERS = "/import/scraping/semestres"
ROUTE_TEACHERS = "/import/scraping/enseignants"
ROUTE_MODULE_HOURS = "/import/scraping/modules/heures"
ROUTE_ADE_SESSIONS = "/import/ade/sessions"
# Un agenda entier est appliqué en une transaction : plus long qu'un import ordinaire.
ADE_TIMEOUT_SECONDS = 180.0

HOURS_FIELDS: dict[str, str] = {
    "Nb heures Cours": "h_cm",
    "Nb heures TD": "h_td",
    "Nb heures TP": "h_tp",
}

type HttpTransport = Callable[[str, dict[str, object], dict[str, str], float], tuple[int, str]]


class ApiImportError(RuntimeError):
    """Erreur de configuration, réseau ou HTTP lors d'un import vers l'API."""


def _describe_detail(detail: object) -> str:
    """Une erreur de validation renvoie les valeurs reçues (noms, mails) : elles sont tues."""
    if not isinstance(detail, list):
        return str(detail)
    return "; ".join(
        f"{'.'.join(map(str, error.get('loc', [])))} : {error.get('msg', '')}"
        for error in detail
        if isinstance(error, dict)
    )


def _extract_error_detail(body: str) -> str:
    try:
        parsed = json.loads(body)
    except ValueError:
        return body.strip()[:200]
    if isinstance(parsed, dict) and "detail" in parsed:
        return _describe_detail(parsed["detail"])
    return body.strip()[:200]


def default_transport(
    url: str,
    payload: dict[str, object],
    headers: dict[str, str],
    timeout: float,
) -> tuple[int, str]:
    """Envoie une requête POST JSON via urllib et renvoie (code_http, corps_texte)."""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status_code = int(getattr(response, "status", HTTP_OK_MIN))
            body = response.read().decode("utf-8", errors="replace")
            return status_code, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, body
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ApiImportError(f"API injoignable ({url}) : {exc}") from exc


def parse_semester_entry(label: str) -> dict[str, object]:
    """Convertit un libellé de semestre (`S5`) en entrée API (`id_semestre`, `semestre`)."""
    digits = "".join(character for character in label if character.isdigit())
    if not digits:
        raise ValueError(f"Semestre sans numéro : {label!r}")
    return {"id_semestre": int(digits), "semestre": label}


def build_module_hours_entry(code: str, details: dict[str, str]) -> dict[str, object] | None:
    """Extrait les volumes horaires reconnus d'une fiche de module."""
    entry: dict[str, object] = {"code_module": code}
    has_hours = False
    for label, field_name in HOURS_FIELDS.items():
        if label in details:
            entry[field_name] = float(details[label].replace(",", "."))
            has_hours = True
    return entry if has_hours else None


@dataclass(frozen=True)
class ApiClient:
    """Client authentifié par jeton Bearer pour les routes d'import de l'API."""

    base_url: str
    token: str
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    transport: HttpTransport = default_transport

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def post_import(self, path: str, payload: dict[str, object]) -> int:
        """Envoie un lot JSON à l'API et renvoie le nombre d'éléments importés."""
        return int(str(self._post(path, payload, self.timeout_seconds)["imported"]))

    def save_planned_sessions(self, snapshot: dict[str, object]) -> dict[str, int]:
        """Envoie l'instantané d'un agenda et renvoie le bilan de l'API."""
        answer = self._post(ROUTE_ADE_SESSIONS, snapshot, ADE_TIMEOUT_SECONDS)
        return {name: value for name, value in answer.items() if isinstance(value, int)}

    def _post(self, path: str, payload: dict[str, object], timeout: float) -> dict[str, object]:
        url = f"{self.base_url.rstrip('/')}{path}"
        status_code, body = self.transport(url, payload, self._headers(), timeout)
        if not (HTTP_OK_MIN <= status_code <= HTTP_OK_MAX):
            detail = _extract_error_detail(body)
            raise ApiImportError(f"Échec de l'import ({status_code}) sur {path} : {detail}")
        try:
            parsed = json.loads(body)
        except ValueError as exc:
            raise ApiImportError(f"Réponse JSON invalide de l'API sur {path}") from exc
        if not isinstance(parsed, dict) or not isinstance(parsed.get("imported"), int):
            raise ApiImportError(f"Réponse inattendue de l'API sur {path}")
        return parsed

    def save_disciplines(self, names: Iterable[str]) -> int:
        items = list(names)
        if not items:
            return 0
        return self.post_import(ROUTE_DISCIPLINES, {"disciplines": items})

    def save_semesters(self, labels: Iterable[str]) -> int:
        entries = [parse_semester_entry(label) for label in labels]
        if not entries:
            return 0
        return self.post_import(ROUTE_SEMESTERS, {"semestres": entries})

    def save_teachers(self, rows: Iterable[tuple[str, str, str]]) -> int:
        entries = [{"prenom": prenom, "nom": nom, "mail": mail} for prenom, nom, mail in rows]
        if not entries:
            return 0
        return self.post_import(ROUTE_TEACHERS, {"enseignants": entries})

    def save_module_hours(self, code: str, details: dict[str, str]) -> int:
        entry = build_module_hours_entry(code, details)
        if entry is None:
            return 0
        return self.post_import(ROUTE_MODULE_HOURS, {"modules": [entry]})

    def save_modules_hours(self, details_by_code: dict[str, dict[str, str]]) -> int:
        entries = [
            entry
            for code, details in details_by_code.items()
            if (entry := build_module_hours_entry(code, details)) is not None
        ]
        if not entries:
            return 0
        return self.post_import(ROUTE_MODULE_HOURS, {"modules": entries})


def from_env(transport: HttpTransport = default_transport) -> ApiClient:
    """Construit un ApiClient depuis LEARNAGEMENT_API_URL et LEARNAGEMENT_API_TOKEN."""
    base_url = os.environ.get(API_URL_ENV, "").strip()
    token = os.environ.get(API_TOKEN_ENV, "").strip()
    if not base_url:
        raise ApiImportError(f"Variable d'environnement manquante : {API_URL_ENV}")
    if not token:
        raise ApiImportError(f"Variable d'environnement manquante : {API_TOKEN_ENV}")
    return ApiClient(base_url=base_url, token=token, transport=transport)
