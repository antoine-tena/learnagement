"""Phase de saisie des vœux : close pour tous les étudiants à la fin de la phase 1.

La ligne unique de MOB_campaign porte la clôture. Chaque écriture de vœux la verrouille dans sa
transaction avant de lire la phase : une clôture lancée en même temps attend la fin des
écritures commencées, et les écritures suivantes la voient.
"""

from typing import Any

from fastapi import HTTPException
from sqlalchemy.engine import Connection

from core.sql import row_lock_clause, utc_timestamp
from models.request import AccessRule, SQLRequest
from models.user import User

from ._db import db_request

MOBILITY_CAMPAIGN_ROW_ID = 1
WISHES_CLOSED_DETAIL = (
    "La saisie des vœux est close : ils ne peuvent plus être ajoutés, modifiés ni soumis."
)
_RI_ROLES = ["relations_internationales"]

_CLOSING_QUERY = "SELECT wishes_closed_at FROM MOB_campaign WHERE id_campaign = :id_campaign"
_SET_CLOSING_QUERY = """
    UPDATE MOB_campaign
    SET wishes_closed_at = :closed_at, wishes_closed_by = :closed_by
    WHERE id_campaign = :id_campaign
"""


def lock_campaign(
    current_user: User,
    conn: Connection,
    rule: AccessRule,
    owner_params: dict[str, Any] | None = None,
) -> bool:
    """Verrouille la campagne jusqu'à la fin de la transaction ; vrai si la saisie est close."""
    params = {"id_campaign": MOBILITY_CAMPAIGN_ROW_ID, **(owner_params or {})}
    query = _CLOSING_QUERY + row_lock_clause(conn)
    request = SQLRequest(request=query, params=params, allowedRolesRequester=rule)
    rows = db_request(current_user, request, conn=conn)
    if not rows:
        # Sans la ligne, rien à verrouiller : on refuse plutôt que de laisser passer.
        raise HTTPException(status_code=500, detail="La campagne de mobilité manque en base.")
    return rows[0]["wishes_closed_at"] is not None


def ensure_wishes_open(current_user: User, conn: Connection, id_etudiant: int) -> None:
    """Refuse (409) toute écriture d'un étudiant sur ses vœux après la clôture."""
    owner_rule = {"roles": [], "owner": {"role": "etudiant", "id": "id_etudiant"}}
    if lock_campaign(current_user, conn, owner_rule, {"id_etudiant": id_etudiant}):
        raise HTTPException(status_code=409, detail=WISHES_CLOSED_DETAIL)


def is_wish_phase_closed(
    current_user: User, rule: AccessRule, owner_params: dict[str, Any]
) -> bool:
    """Lecture seule, pour l'affichage : n'autorise aucune écriture."""
    params = {"id_campaign": MOBILITY_CAMPAIGN_ROW_ID, **owner_params}
    request = SQLRequest(request=_CLOSING_QUERY, params=params, allowedRolesRequester=rule)
    rows = db_request(current_user, request)
    return bool(rows) and rows[0]["wishes_closed_at"] is not None


def _set_closing(
    current_user: User, conn: Connection, closing: tuple[str | None, int | None]
) -> None:
    params = {
        "closed_at": closing[0],
        "closed_by": closing[1],
        "id_campaign": MOBILITY_CAMPAIGN_ROW_ID,
    }
    request = SQLRequest(request=_SET_CLOSING_QUERY, params=params, allowedRolesRequester=_RI_ROLES)
    db_request(current_user, request, conn=conn)


def close_wishes(current_user: User, conn: Connection) -> None:
    """À appeler avant toute autre écriture : attend les écritures de vœux en cours."""
    lock_campaign(current_user, conn, _RI_ROLES)
    _set_closing(current_user, conn, (utc_timestamp(), current_user.id))


def reopen_wishes(current_user: User, conn: Connection) -> None:
    _set_closing(current_user, conn, (None, None))
