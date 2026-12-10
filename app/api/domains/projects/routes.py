"""Routes des projets : création du laissez-passer 30 s et `forwardAuth` Traefik."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from api.dependencies import get_current_active_user
from db.connection import get_connection
from models.user import User

from . import service
from .schemas import ProjectPassResponse
from .tokens import PROJECT_SESSION_COOKIE

router = APIRouter()


@router.post("/projects/{project_name}/pass", tags=["Projects"], response_model=ProjectPassResponse)
def create_project_pass(
    project_name: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ProjectPassResponse:
    """Délivre un laissez-passer à usage unique (30 s) pour ouvrir un projet."""
    with get_connection() as conn:
        created = service.create_pass(conn, project_name, current_user, datetime.now(UTC))
    return ProjectPassResponse(pass_token=created.token, expires_at=created.expires_at.isoformat())


@router.get("/projects/auth", tags=["Projects"], response_model=None)
def forward_auth(request: Request) -> Response:
    """Validation Traefik `forwardAuth` : échange le laissez-passer ou émet `X-Project-Token`."""
    forwarded_host = request.headers.get("X-Forwarded-Host") or request.headers.get("Host", "")
    forwarded_uri = request.headers.get("X-Forwarded-Uri") or str(request.url.path)
    if not request.headers.get("X-Forwarded-Uri") and request.url.query:
        forwarded_uri = f"{forwarded_uri}?{request.url.query}"
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "")
    session_cookie = request.cookies.get(PROJECT_SESSION_COOKIE)
    with get_connection() as conn:
        return service.authorize_forward_request(
            conn=conn,
            forwarded_host=forwarded_host,
            forwarded_uri=forwarded_uri,
            forwarded_proto=forwarded_proto,
            session_cookie=session_cookie,
            now=datetime.now(UTC),
        )
