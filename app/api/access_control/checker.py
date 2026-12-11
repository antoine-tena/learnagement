from typing import Any

from fastapi import HTTPException, status

from access_control.rules import evaluate_rule, get_route_rule
from models.request import SQLRequest
from models.user import SERVICE_READONLY_ROLE, User


def _is_readonly_sql(sql: str) -> bool:
    return sql.lstrip().upper().startswith(("SELECT", "WITH"))


def check_access(
    request: SQLRequest,
    user: User | None = None,
) -> None:
    """
    Vérifie que user a le droit d'exécuter la requête query_key.
    Lève HTTPException si refusé.
    """
    if user is not None and user.main_role == SERVICE_READONLY_ROLE:
        if not _is_readonly_sql(request.request):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé")
        return

    granted = evaluate_rule(request.allowedRolesRequester, user, request.params)
    if not granted:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé")


def check_route_access(
    method: str,
    path: str,
    user: User | None = None,
    params: dict[str, Any] | None = None,
) -> None:
    """Vérifie que user satisfait la règle déclarée dans access_control.rules pour la route."""
    rule = get_route_rule(method, path)
    if not evaluate_rule(rule, user, params):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé")
