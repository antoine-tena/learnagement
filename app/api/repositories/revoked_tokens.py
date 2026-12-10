"""Stockage en base des jetons JWT révoqués à la déconnexion (learnagement#T-68)."""

from datetime import UTC, datetime

from sqlalchemy import text

from db.connection import get_connection, get_read_connection


def revoke_token(jti: str, expires_at: datetime) -> None:
    """Enregistre un `jti` comme révoqué jusqu'à `expires_at` et purge les entrées expirées."""
    now = datetime.now(UTC).replace(tzinfo=None)
    exp_naive = expires_at.astimezone(UTC).replace(tzinfo=None) if expires_at.tzinfo else expires_at
    with get_connection() as conn:
        conn.execute(
            text("DELETE FROM LNM_revoked_token WHERE expires_at < :now"),
            {"now": now},
        )
        exists = conn.execute(
            text("SELECT 1 FROM LNM_revoked_token WHERE jti = :jti"),
            {"jti": jti},
        ).first()
        if not exists:
            conn.execute(
                text("INSERT INTO LNM_revoked_token (jti, expires_at) VALUES (:jti, :expires_at)"),
                {"jti": jti, "expires_at": exp_naive},
            )


def is_token_revoked(jti: str) -> bool:
    """Vrai si le `jti` a été révoqué et n'est pas encore expiré."""
    now = datetime.now(UTC).replace(tzinfo=None)
    with get_read_connection() as conn:
        row = conn.execute(
            text("SELECT 1 FROM LNM_revoked_token WHERE jti = :jti AND expires_at >= :now"),
            {"jti": jti, "now": now},
        ).first()
    return row is not None
