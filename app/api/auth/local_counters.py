"""Compteurs en mémoire de ce processus : le repli quand la base ne répond pas.

Mêmes règles que `repositories.throttle_counters`, mais chaque processus compte de son côté.
"""

from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock


@dataclass
class LocalCounter:
    """Le total d'une clé, la fin de son verrouillage et sa péremption."""

    hits: int
    locked_until: float
    expires_at: float


_lock = Lock()
_counters: dict[str, LocalCounter] = {}


def add_hits(
    counter_key: str,
    *,
    now: float,
    ttl_seconds: float,
    renews_expiry: bool = False,
    lock_seconds: Callable[[int], float] | None = None,
) -> int:
    with _lock:
        counter = _counters.get(counter_key)
        if counter is None or counter.expires_at < now:
            counter = LocalCounter(hits=0, locked_until=0.0, expires_at=now + ttl_seconds)
            _counters[counter_key] = counter
        counter.hits += 1
        if renews_expiry:
            counter.expires_at = now + ttl_seconds
        if lock_seconds:
            counter.locked_until = now + lock_seconds(counter.hits)
        return counter.hits


def locked_until(counter_keys: list[str], now: float) -> float:
    with _lock:
        found = [_counters.get(key) for key in counter_keys]
    locks = [counter.locked_until for counter in found if counter and counter.expires_at >= now]
    return max(locks, default=0.0)


def forget(counter_key: str) -> None:
    with _lock:
        _counters.pop(counter_key, None)


def purge_expired(now: float) -> None:
    with _lock:
        for key in [key for key, counter in _counters.items() if counter.expires_at < now]:
            del _counters[key]


def clear() -> None:
    with _lock:
        _counters.clear()
