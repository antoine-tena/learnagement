import re

from sqlalchemy import text
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.engine import Connection

from db.connection import get_connection
from models.request import SQLRequest
from models.user import User
from core.logging import logger, compact_sql

from fastapi import HTTPException

from access_control.checker import check_access


##############################
# Request API

_PYFORMAT = re.compile(r"%\((\w+)\)s")

def _to_named(sql: str) -> str:
    """Shim transitoire : %(x)s -> :x (à supprimer après migration des requêtes)."""
    return _PYFORMAT.sub(r":\1", sql)

def _execute(conn: Connection, request: SQLRequest) -> list[dict]:
    result = conn.execute(text(_to_named(request.request)), request.params or {})
    return [dict(r) for r in result.mappings()] if result.returns_rows else []


def db_request(requester: User, request: SQLRequest, conn: Connection | None = None):
    """
    Sans `conn` : une connexion et une transaction pour cette seule requête (comportement actuel).
    Avec `conn` : la requête s'exécute dans la transaction de l'appelant, sans commit ici.
    L'appelant ouvre la transaction avec `with get_connection() as conn:`.
    """
    sql_log = compact_sql(request.request)

    if requester:
        logger.info(
            f"User {requester.id} has role {requester.roles} requests "
            f"sql='{sql_log}' params={request.params} "
            f"allowedRolesRequester={request.allowedRolesRequester}"
        )
    else:
        logger.info(
            f"Anonymous user requests sql='{sql_log}' params={request.params} "
            f"allowedRolesRequester={request.allowedRolesRequester}"
        )

    check_access(request=request, user=requester)
    
    rows = []

    try:
        if conn is not None:
            return _execute(conn, request)
        with get_connection() as conn:
            result = conn.execute(text(_to_named(request.request)), request.params or {})
            rows = [dict(r) for r in result.mappings()] if result.returns_rows else []
    except PoolTimeout:
        raise HTTPException(status_code=503, detail="Database busy, retry later")
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=f"Database request failed")
    return rows
