"""Délégation des appels base de données via le paquet lnm_evaluation."""

from contextlib import AbstractContextManager

from sqlalchemy import Connection

import api.dependencies as api_dependencies
from api.dependencies import Rows
from models.request import SQLRequest
from models.user import User


def db_request(
    requester: User | None,
    request: SQLRequest,
    conn: Connection | None = None,
) -> Rows:
    """Délègue à domains.lnm_evaluation.db_request pour préserver les monkeypatches."""
    import domains.lnm_evaluation as pkg

    if conn is None:
        return pkg.db_request(requester, request)
    return pkg.db_request(requester, request, conn=conn)


def get_connection() -> AbstractContextManager[Connection]:
    """Connexion et transaction, lues à l'appel pour que les tests puissent les remplacer."""
    return api_dependencies.get_connection()
