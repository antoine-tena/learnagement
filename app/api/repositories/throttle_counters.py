"""Compteurs des limites en base : tous les processus de l'API lisent les mêmes.

Un compteur périmé (`expires_at` passé) repart de zéro. Les instants sont en secondes depuis
l'époque (UTC), comparables d'un processus ou d'une machine à l'autre.
"""

from collections.abc import Callable

from sqlalchemy import Connection, bindparam, text

from db.connection import get_connection, get_read_connection

_INSERT = """
    INSERT INTO LNM_throttle_counter (counter_key, hits, locked_until, expires_at)
    VALUES (:counter_key, :amount, 0, :expires_at)
"""
# `expires_at` en dernier : MySQL lit les affectations de gauche à droite.
_ASSIGNMENTS = """
    hits = CASE WHEN LNM_throttle_counter.expires_at < :now
        THEN :amount ELSE LNM_throttle_counter.hits + :amount END,
    locked_until = CASE WHEN LNM_throttle_counter.expires_at < :now
        THEN 0 ELSE LNM_throttle_counter.locked_until END,
    expires_at = CASE WHEN LNM_throttle_counter.expires_at < :now OR :renews_expiry = 1
        THEN :expires_at ELSE LNM_throttle_counter.expires_at END
"""
_MYSQL_UPSERT = f"{_INSERT} ON DUPLICATE KEY UPDATE {_ASSIGNMENTS}"
_STANDARD_UPSERT = f"{_INSERT} ON CONFLICT (counter_key) DO UPDATE SET {_ASSIGNMENTS}"


def _upsert_for(conn: Connection) -> str:
    return _MYSQL_UPSERT if conn.dialect.name == "mysql" else _STANDARD_UPSERT


def add_hits(
    counter_key: str,
    *,
    now: float,
    ttl_seconds: float,
    amount: int = 1,
    renews_expiry: bool = False,
    lock_seconds: Callable[[int], float] | None = None,
) -> int:
    """Ajoute au compteur et rend son total, sans perdre l'ajout d'un autre processus.

    `renews_expiry` repousse la péremption à chaque ajout ; sinon elle reste celle du premier.
    """
    values = {
        "counter_key": counter_key,
        "amount": amount,
        "now": now,
        "expires_at": now + ttl_seconds,
        "renews_expiry": int(renews_expiry),
    }
    with get_connection() as conn:
        # L'écriture verrouille la ligne jusqu'à la fin de la transaction.
        conn.execute(text(_upsert_for(conn)), values)
        hits = int(
            conn.execute(
                text("SELECT hits FROM LNM_throttle_counter WHERE counter_key = :counter_key"),
                {"counter_key": counter_key},
            ).scalar_one()
        )
        if lock_seconds:
            conn.execute(
                text(
                    "UPDATE LNM_throttle_counter SET locked_until = :locked_until "
                    "WHERE counter_key = :counter_key"
                ),
                {"counter_key": counter_key, "locked_until": now + lock_seconds(hits)},
            )
    return hits


def locked_until(counter_keys: list[str], now: float) -> float:
    """La fin du verrouillage le plus long de ces compteurs, 0 sans verrou."""
    query = text(
        "SELECT MAX(locked_until) FROM LNM_throttle_counter "
        "WHERE counter_key IN :counter_keys AND expires_at >= :now"
    ).bindparams(bindparam("counter_keys", expanding=True))
    with get_read_connection() as conn:
        latest = conn.execute(query, {"counter_keys": counter_keys, "now": now}).scalar()
    return float(latest or 0.0)


def read_window(counter_key: str, now: float) -> tuple[int, float]:
    """Le total et la péremption d'un compteur vivant, sinon `(0, now)`."""
    query = text(
        "SELECT hits, expires_at FROM LNM_throttle_counter "
        "WHERE counter_key = :counter_key AND expires_at >= :now"
    )
    with get_read_connection() as conn:
        row = conn.execute(query, {"counter_key": counter_key, "now": now}).first()
    return (int(row.hits), float(row.expires_at)) if row else (0, now)


def forget(counter_key: str) -> None:
    with get_connection() as conn:
        conn.execute(
            text("DELETE FROM LNM_throttle_counter WHERE counter_key = :counter_key"),
            {"counter_key": counter_key},
        )


def forget_kind(kind: str) -> None:
    """Oublie tous les compteurs d'une sorte (le préfixe de leur clé)."""
    with get_connection() as conn:
        conn.execute(
            text("DELETE FROM LNM_throttle_counter WHERE counter_key LIKE :prefix"),
            {"prefix": f"{kind}:%"},
        )


def purge_expired(now: float) -> None:
    with get_connection() as conn:
        conn.execute(text("DELETE FROM LNM_throttle_counter WHERE expires_at < :now"), {"now": now})


def check_table() -> None:
    """Lève une erreur SQL si la table ne répond pas."""
    with get_read_connection() as conn:
        conn.execute(text("SELECT 1 FROM LNM_throttle_counter LIMIT 1")).first()
