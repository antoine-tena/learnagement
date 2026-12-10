"""Schémas de réponse pour les laissez-passer de projets."""

from pydantic import BaseModel


class ProjectPassResponse(BaseModel):
    """Laissez-passer à usage unique (30 s) vers un projet."""

    pass_token: str
    expires_at: str
