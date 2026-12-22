"""Limite des échecs de connexion, comptée en base pour tous les processus de l'API.

Deux compteurs par échec : le couple compte + adresse, strict ; l'adresse seule, tolérante
(un campus partage une adresse). Au-delà des échecs gratuits, le verrouillage double à chaque
échec jusqu'à `MAX_DELAY_SECONDS`. Un compte qui reçoit trop d'échecs de toutes adresses dans
l'heure est signalé dans le journal, sans jamais être bloqué : un tiers ne verrouille pas le
compte d'un autre.

Base injoignable : la connexion n'est pas refusée pour autant. Le processus compte alors en
mémoire (`auth.local_counters`), avec les mêmes seuils, et le journal porte l'erreur
`auth.throttle_store_unavailable`. Ses verrous locaux restent appliqués après le retour de la base.

Le journal ne porte ni login, ni mail, ni adresse : seulement des nombres. La base non plus,
ses clés sont des empreintes (`core.counter_keys`).
"""

import time
from collections.abc import Callable
from functools import partial

from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError

from auth import local_counters
from core.counter_keys import counter_key
from core.logging import logger
from repositories import throttle_counters

FREE_ATTEMPTS_PER_ACCOUNT_AND_IP = 5
FREE_ATTEMPTS_PER_IP = 30
BASE_DELAY_SECONDS = 30
MAX_DELAY_SECONDS = 900
MAX_DELAY_DOUBLINGS = 10
WINDOW_SECONDS = 3600
PURGE_EVERY_SECONDS = 60
ACCOUNT_ALERT_FAILURES = 50
MAX_LOGIN_LENGTH = 128
TOO_MANY_ATTEMPTS_MESSAGE = "Trop de tentatives, réessayez plus tard"

_last_purge = 0.0


def _now() -> float:
    """Secondes depuis l'époque (UTC) : tous les processus comparent les mêmes instants."""
    return time.time()


def _normalise(login: str) -> str:
    return (login or "").strip().lower()[:MAX_LOGIN_LENGTH]


def _account_and_ip_key(login: str, ip: str) -> str:
    return counter_key("account_ip", f"{_normalise(login)}|{ip}")


def _keys(login: str, ip: str) -> list[tuple[str, int]]:
    """Les clés d'un essai : (clé, échecs gratuits)."""
    return [
        (_account_and_ip_key(login, ip), FREE_ATTEMPTS_PER_ACCOUNT_AND_IP),
        (counter_key("ip", ip), FREE_ATTEMPTS_PER_IP),
    ]


def _delay(failures: int, free_attempts: int) -> float:
    if failures < free_attempts:
        return 0.0
    doublings = min(failures - free_attempts, MAX_DELAY_DOUBLINGS)
    return min(BASE_DELAY_SECONDS * (1 << doublings), MAX_DELAY_SECONDS)


def _report_store_failure(error: SQLAlchemyError) -> None:
    logger.error("auth.throttle_store_unavailable", error_type=type(error).__name__)


def _purge(now: float) -> None:
    """Oublie les échecs anciens, une fois par `PURGE_EVERY_SECONDS` dans ce processus."""
    global _last_purge
    if now - _last_purge < PURGE_EVERY_SECONDS:
        return
    _last_purge = now
    local_counters.purge_expired(now)
    try:
        throttle_counters.purge_expired(now)
    except SQLAlchemyError as error:
        _report_store_failure(error)


def check(login: str, ip: str) -> None:
    """Lève 429 si le couple compte + adresse ou l'adresse est verrouillé."""
    now = _now()
    _purge(now)
    keys = [key for key, _ in _keys(login, ip)]
    locked_until = local_counters.locked_until(keys, now)
    try:
        locked_until = max(locked_until, throttle_counters.locked_until(keys, now))
    except SQLAlchemyError as error:
        _report_store_failure(error)
    wait = locked_until - now
    if wait > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=TOO_MANY_ATTEMPTS_MESSAGE,
            headers={"Retry-After": str(int(wait) + 1)},
        )


def _add_failure(
    key: str,
    now: float,
    *,
    renews_expiry: bool,
    lock_seconds: Callable[[int], float] | None = None,
) -> int:
    """Compte en base, ou dans ce processus si elle ne répond pas."""
    try:
        return throttle_counters.add_hits(
            key,
            now=now,
            ttl_seconds=WINDOW_SECONDS,
            renews_expiry=renews_expiry,
            lock_seconds=lock_seconds,
        )
    except SQLAlchemyError as error:
        _report_store_failure(error)
        return local_counters.add_hits(
            key,
            now=now,
            ttl_seconds=WINDOW_SECONDS,
            renews_expiry=renews_expiry,
            lock_seconds=lock_seconds,
        )


def register_failure(login: str, ip: str) -> None:
    now = _now()
    for key, free_attempts in _keys(login, ip):
        lock_seconds = partial(_delay, free_attempts=free_attempts)
        _add_failure(key, now, renews_expiry=True, lock_seconds=lock_seconds)
    # Compte seul : on compte et on signale, on ne bloque jamais.
    account_key = counter_key("account", _normalise(login))
    failures = _add_failure(account_key, now, renews_expiry=False)
    if failures == ACCOUNT_ALERT_FAILURES:
        logger.warning("auth.account_failures_alert", failures=failures)


def reset(login: str, ip: str) -> None:
    """Après un succès : le couple compte + adresse repart à zéro, pas l'adresse seule."""
    key = _account_and_ip_key(login, ip)
    local_counters.forget(key)
    try:
        throttle_counters.forget(key)
    except SQLAlchemyError as error:
        _report_store_failure(error)


def clear() -> None:
    """Efface la mémoire de ce processus (les tests, qui ont chacun leur base)."""
    global _last_purge
    _last_purge = 0.0
    local_counters.clear()
