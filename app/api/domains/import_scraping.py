"""Routes d'import protégées pour les données issues du scraping (learnagement#T-49)."""

import re
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator, model_validator

from access_control.checker import check_route_access
from access_control.rules import get_route_rule
from api.dependencies import db_request, get_connection, get_current_active_user
from db.person_id import allocate_person_id, person_id_transaction
from models.request import SQLRequest
from models.user import User

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/import/scraping", tags=["administratif", "import"])

MAX_IMPORT_ITEMS = 1000
MAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

ROUTE_DISCIPLINES = "/import/scraping/disciplines"
ROUTE_SEMESTERS = "/import/scraping/semestres"
ROUTE_TEACHERS = "/import/scraping/enseignants"
ROUTE_MODULE_HOURS = "/import/scraping/modules/heures"

IMPORT_ROLES = get_route_rule("POST", ROUTE_DISCIPLINES)

INSERT_DISCIPLINE = "INSERT INTO MAQUETTE_discipline (nom) VALUES (:nom)"
INSERT_SEMESTER = (
    "INSERT INTO LNM_semestre (id_semestre, semestre) VALUES (:id_semestre, :semestre)"
)
INSERT_TEACHER = (
    "INSERT INTO LNM_enseignant "
    '(id_enseignant, prenom, nom, mail, "service statutaire", decharge) '
    "VALUES (:id_enseignant, :prenom, :nom, :mail, 0, 0)"
)
UPDATE_MODULE_HCM = (
    'UPDATE MAQUETTE_module SET "hCM" = :hours WHERE LOWER(code_module) = LOWER(:code_module)'
)
UPDATE_MODULE_HTD = (
    'UPDATE MAQUETTE_module SET "hTD" = :hours WHERE LOWER(code_module) = LOWER(:code_module)'
)
UPDATE_MODULE_HTP = (
    'UPDATE MAQUETTE_module SET "hTP" = :hours WHERE LOWER(code_module) = LOWER(:code_module)'
)

ACCESS_QUERIES = {
    name: {"request": sql, "allowedRolesRequester": IMPORT_ROLES}
    for name, sql in (
        ("insert_discipline", INSERT_DISCIPLINE),
        ("insert_semester", INSERT_SEMESTER),
        ("insert_teacher", INSERT_TEACHER),
        ("update_module_hcm", UPDATE_MODULE_HCM),
        ("update_module_htd", UPDATE_MODULE_HTD),
        ("update_module_htp", UPDATE_MODULE_HTP),
    )
}


def _strip_non_empty(value: Any) -> Any:  # noqa: ANN401 (valeur brute avant validation)
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("la valeur ne peut pas être vide")
        return cleaned
    return value


class DisciplinesImportPayload(BaseModel):
    disciplines: list[str] = Field(min_length=1, max_length=MAX_IMPORT_ITEMS)

    @field_validator("disciplines", mode="before")
    @classmethod
    def strip_names(cls, value: Any) -> Any:  # noqa: ANN401 (valeur brute avant validation)
        if isinstance(value, list):
            return [_strip_non_empty(item) for item in value]
        return value


class SemesterIn(BaseModel):
    id_semestre: int = Field(gt=0)
    semestre: str

    @field_validator("semestre", mode="before")
    @classmethod
    def strip_label(cls, value: Any) -> Any:  # noqa: ANN401 (valeur brute avant validation)
        return _strip_non_empty(value)


class SemestersImportPayload(BaseModel):
    semestres: list[SemesterIn] = Field(min_length=1, max_length=MAX_IMPORT_ITEMS)


class TeacherIn(BaseModel):
    prenom: str
    nom: str
    mail: str

    @field_validator("prenom", "nom", "mail", mode="before")
    @classmethod
    def strip_text(cls, value: Any) -> Any:  # noqa: ANN401 (valeur brute avant validation)
        return _strip_non_empty(value)

    @field_validator("mail")
    @classmethod
    def validate_mail(cls, value: str) -> str:
        normalized = value.lower()
        if not MAIL_PATTERN.match(normalized):
            raise ValueError("adresse mail invalide")
        return normalized


class TeachersImportPayload(BaseModel):
    enseignants: list[TeacherIn] = Field(min_length=1, max_length=MAX_IMPORT_ITEMS)


class ModuleHoursIn(BaseModel):
    code_module: str
    h_cm: float | None = Field(default=None, ge=0)
    h_td: float | None = Field(default=None, ge=0)
    h_tp: float | None = Field(default=None, ge=0)

    @field_validator("code_module", mode="before")
    @classmethod
    def strip_code(cls, value: Any) -> Any:  # noqa: ANN401 (valeur brute avant validation)
        return _strip_non_empty(value)

    @model_validator(mode="after")
    def require_at_least_one_hour(self) -> ModuleHoursIn:
        if self.h_cm is None and self.h_td is None and self.h_tp is None:
            raise ValueError("au moins un volume horaire (h_cm, h_td, h_tp) est requis")
        return self


class ModuleHoursImportPayload(BaseModel):
    modules: list[ModuleHoursIn] = Field(min_length=1, max_length=MAX_IMPORT_ITEMS)


class ImportResult(BaseModel):
    imported: int


def _execute_batch(
    current_user: User,
    route_path: str,
    statements: list[tuple[str, dict[str, Any]]],
) -> ImportResult:
    """Exécute un lot d'écritures paramétrées dans une transaction unique."""
    check_route_access("POST", route_path, current_user)
    with get_connection() as conn:
        for sql, params in statements:
            request = SQLRequest(
                request=sql,
                params=params,
                allowedRolesRequester=IMPORT_ROLES,
            )
            db_request(current_user, request, conn=conn)
    count = len(statements)
    logger.info("import_scraping.completed", route=route_path, user_id=current_user.id, count=count)
    return ImportResult(imported=count)


def _module_hour_statements(modules: list[ModuleHoursIn]) -> list[tuple[str, dict[str, Any]]]:
    statements: list[tuple[str, dict[str, Any]]] = []
    for item in modules:
        for hours, query in (
            (item.h_cm, UPDATE_MODULE_HCM),
            (item.h_td, UPDATE_MODULE_HTD),
            (item.h_tp, UPDATE_MODULE_HTP),
        ):
            if hours is not None:
                statements.append((query, {"hours": hours, "code_module": item.code_module}))
    return statements


@router.post("/disciplines", summary="Importe des disciplines scrapées")
def import_disciplines(
    payload: DisciplinesImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ImportResult:
    statements = [(INSERT_DISCIPLINE, {"nom": name}) for name in payload.disciplines]
    return _execute_batch(current_user, ROUTE_DISCIPLINES, statements)


@router.post("/semestres", summary="Importe des semestres scrapés")
def import_semesters(
    payload: SemestersImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ImportResult:
    statements = [
        (INSERT_SEMESTER, {"id_semestre": item.id_semestre, "semestre": item.semestre})
        for item in payload.semestres
    ]
    return _execute_batch(current_user, ROUTE_SEMESTERS, statements)


@router.post("/enseignants", summary="Importe des enseignants scrapés")
def import_teachers(
    payload: TeachersImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ImportResult:
    check_route_access("POST", ROUTE_TEACHERS, current_user)
    with person_id_transaction(get_connection) as conn:
        for item in payload.enseignants:
            request = SQLRequest(
                request=INSERT_TEACHER,
                params={
                    "id_enseignant": allocate_person_id(conn),
                    "prenom": item.prenom,
                    "nom": item.nom,
                    "mail": item.mail,
                },
                allowedRolesRequester=IMPORT_ROLES,
            )
            db_request(current_user, request, conn=conn)
    count = len(payload.enseignants)
    logger.info(
        "import_scraping.completed", route=ROUTE_TEACHERS, user_id=current_user.id, count=count
    )
    return ImportResult(imported=count)


@router.post("/modules/heures", summary="Met à jour les volumes horaires de modules scrapés")
def import_module_hours(
    payload: ModuleHoursImportPayload,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ImportResult:
    statements = _module_hour_statements(payload.modules)
    return _execute_batch(current_user, ROUTE_MODULE_HOURS, statements)
