import os
from collections.abc import Awaitable, Callable
from typing import Any

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from auth import authenticate
from auth.service_token import READONLY_SERVICE_ALLOWED_ROUTES
from core.logging import logger, uvicorn_log_config
from core.monitoring import init_monitoring
from core.projects import is_project_origin
from core.rate_limit import limiter
from core.telemetry import init_telemetry
from domains import (
    account_activation,
    apc_competence,
    apc_data,
    apc_kpi_competence,
    curriculum_graph,
    import_ade,
    import_scraping,
    lnm_calendar,
    lnm_enseignant,
    lnm_etudiant,
    lnm_evaluation,
    lnm_filiere,
    lnm_mobility_assignment,
    lnm_rendu_module,
    lnm_university,
    maquette_module,
    maquette_module_creation,
    projects,
    student_import,
)
from system import access_auth, check

init_monitoring()

# Aucun CORS : l'API n'est appelée que par les serveurs (front PHP, tableaux de bord, proxy du front
# Next.js), jamais par un navigateur ; une origine ouverte à tous avec les cookies ne servirait
# qu'à un site tiers.
app = FastAPI(
    title="Learnagement API",
    description=(
        "API de Learnagement. Les projets externes autorisés peuvent consulter en lecture seule "
        "les routes GET de maquettes et de modules via `Authorization: Bearer "
        "<READONLY_SERVICE_TOKEN>` (schéma `ServiceTokenBearer`)."
    ),
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
init_telemetry(app)

WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


@app.middleware("http")
async def reject_project_write_origin(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Refuse toute écriture envoyée depuis la page d'un projet (contrôle de `Origin`)."""
    origin = request.headers.get("origin")
    if request.method in WRITE_METHODS and origin and is_project_origin(origin):
        return JSONResponse(status_code=403, content={"detail": "Project origin write forbidden"})
    return await call_next(request)


app.include_router(authenticate.router)
app.include_router(check.router)
app.include_router(access_auth.router)
app.include_router(projects.router)
app.include_router(lnm_enseignant.router)
app.include_router(lnm_etudiant.router)
app.include_router(lnm_university.router)
app.include_router(lnm_filiere.router)
app.include_router(maquette_module.router)
app.include_router(maquette_module_creation.router)
app.include_router(lnm_rendu_module.router)
app.include_router(lnm_evaluation.router)
app.include_router(apc_data.router)
app.include_router(apc_kpi_competence.router)
app.include_router(apc_competence.router)
app.include_router(lnm_calendar.router)
app.include_router(lnm_mobility_assignment.router)
app.include_router(account_activation.router)
app.include_router(curriculum_graph.router)
app.include_router(import_scraping.router)
app.include_router(import_ade.router)
app.include_router(student_import.router)


# Classical health
@app.get("/health", response_model=None)
@app.get("/api/health", response_model=None)
def health() -> object:
    return {"status": "ok"}


@app.get("/", response_model=None)
async def root() -> object:
    return {"message": "Hello, I'm Learnagement BackEnd!"}


def custom_openapi() -> dict[str, Any]:
    """Enrichit le schéma OpenAPI avec le contrat du jeton de service en lecture seule."""
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    components = schema.setdefault("components", {})
    security_schemes = components.setdefault("securitySchemes", {})
    security_schemes["ServiceTokenBearer"] = {
        "type": "http",
        "scheme": "bearer",
        "description": (
            "Jeton de service en lecture seule (`READONLY_SERVICE_TOKEN`). "
            "Restreint aux routes GET de maquettes et de modules ; renvoie 403 sur toute autre "
            "route ou méthode d'écriture, et 401 si absent ou invalide."
        ),
    }

    paths: dict[str, Any] = schema.get("paths", {})
    for path in sorted(READONLY_SERVICE_ALLOWED_ROUTES):
        get_op = paths.get(path, {}).get("get")
        if not isinstance(get_op, dict):
            continue
        security: list[dict[str, list[str]]] = get_op.setdefault("security", [])
        if {"ServiceTokenBearer": []} not in security:
            security.append({"ServiceTokenBearer": []})
        get_op["x-readonly-service-token"] = True

    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi


# Silence d'un travailleur avant qu'uvicorn ne le remplace. Il ne répond qu'une fois l'application
# importée, et ses 5 s par défaut tuent sans fin ceux d'une machine chargée.
API_WORKER_SILENCE_MAX_SECONDS = 120


def _parse_workers(raw: str | None) -> int:
    """Lit API_WORKERS (>= 1, 1 par défaut)."""
    if not raw or not raw.strip():
        return 1
    try:
        return max(1, int(raw))
    except ValueError:
        return 1


if __name__ == "__main__":
    logger.info("backend.start")

    is_prod = os.getenv("ENV", "dev") == "prod"
    ssl_dir = os.getenv("DOCKER_SSL_INTERNAL_DIR")
    workers = _parse_workers(os.getenv("API_WORKERS"))

    uvicorn_kwargs: dict[str, Any] = {
        "host": "0.0.0.0",
        "port": 4000,
        # `core.client_address` est le seul à lire l'adresse du client (X-Client-IP, avec le
        # secret) : uvicorn croirait X-Forwarded-For, sans secret, de toute requête venue de
        # 127.0.0.1 ou de `forwarded_allow_ips`.
        "proxy_headers": False,
        "workers": workers,
        "timeout_worker_healthcheck": API_WORKER_SILENCE_MAX_SECONDS,
    }

    if is_prod and ssl_dir:
        uvicorn_kwargs.update(
            {
                "ssl_certfile": os.path.join(ssl_dir, "cert.pem"),
                "ssl_keyfile": os.path.join(ssl_dir, "key.pem"),
            }
        )

    target: Any = "app:app" if workers > 1 else app
    uvicorn.run(target, log_config=uvicorn_log_config(), **uvicorn_kwargs)
