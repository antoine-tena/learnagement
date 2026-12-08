"""Limite des échecs de connexion, gardée en mémoire de ce processus (une seule instance d'uvicorn).

Deux compteurs par échec : le couple compte + adresse, strict ; l'adresse seule, tolérante
(un campus partage une adresse). Au-delà des échecs gratuits, le verrouillage double à chaque
échec jusqu'à `MAX_DELAY_SECONDS`. Un compte qui reçoit trop d'échecs de toutes adresses est
signalé dans le journal, sans jamais être bloqué : un tiers ne verrouille pas le compte d'un autre.

Le journal ne porte ni login, ni mail, ni adresse : seulement des nombres.
Plusieurs processus demanderaient un stockage partagé (Redis).
"""

import time
from dataclasses import dataclass
from threading import Lock

from fastapi import HTTPException, status

from core.logging import logger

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


@dataclass
class FailureCounter:
    """Les échecs d'une clé : leur nombre, la fin du verrouillage et l'instant du dernier."""

    failures: int
    locked_until: float
    last_failure: float


_lock = Lock()
_counters: dict[str, FailureCounter] = {}
_account_failures: dict[str, list[float]] = {}
_last_purge = 0.0


def _now() -> float:
    """Horloge monotone : seules des durées comptent ici, jamais une date de calendrier."""
    return time.monotonic()


def _normalise(login: str) -> str:
    return (login or "").strip().lower()[:MAX_LOGIN_LENGTH]


def _keys(login: str, ip: str) -> list[tuple[str, str, int]]:
    """Les clés d'un essai : (type, clé, échecs gratuits)."""
    return [
        ("account_and_ip", f"ui:{_normalise(login)}|{ip}", FREE_ATTEMPTS_PER_ACCOUNT_AND_IP),
        ("ip", f"ip:{ip}", FREE_ATTEMPTS_PER_IP),
    ]


def _delay(failures: int, free_attempts: int) -> float:
    if failures < free_attempts:
        return 0.0
    doublings = min(failures - free_attempts, MAX_DELAY_DOUBLINGS)
    return min(BASE_DELAY_SECONDS * (1 << doublings), MAX_DELAY_SECONDS)


def _purge(now: float) -> None:
    """Oublie les échecs anciens ; à appeler sous verrou."""
    global _last_purge
    if now - _last_purge < PURGE_EVERY_SECONDS:
        return
    _last_purge = now
    for key in [k for k, c in _counters.items() if now - c.last_failure > WINDOW_SECONDS]:
        del _counters[key]
    for account in list(_account_failures):
        recent = [t for t in _account_failures[account] if now - t < WINDOW_SECONDS]
        if recent:
            _account_failures[account] = recent
        else:
            del _account_failures[account]


def check(login: str, ip: str) -> None:
    """Lève 429 si le couple compte + adresse ou l'adresse est verrouillé."""
    now = _now()
    wait = 0.0
    with _lock:
        _purge(now)
        for _, key, _ in _keys(login, ip):
            counter = _counters.get(key)
            if counter and now - counter.last_failure <= WINDOW_SECONDS:
                wait = max(wait, counter.locked_until - now)
    if wait > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=TOO_MANY_ATTEMPTS_MESSAGE,
            headers={"Retry-After": str(int(wait) + 1)},
        )


def _count_failure(key: str, free_attempts: int, now: float) -> None:
    counter = _counters.get(key)
    if counter is None or now - counter.last_failure > WINDOW_SECONDS:
        counter = FailureCounter(failures=0, locked_until=0.0, last_failure=now)
        _counters[key] = counter
    counter.failures += 1
    counter.last_failure = now
    counter.locked_until = now + _delay(counter.failures, free_attempts)


def _count_account_failure(login: str, now: float) -> None:
    """Compte seul : on compte et on signale, on ne bloque jamais."""
    account = _normalise(login)
    recent = [t for t in _account_failures.get(account, []) if now - t < WINDOW_SECONDS]
    recent.append(now)
    _account_failures[account] = recent
    if len(recent) == ACCOUNT_ALERT_FAILURES:
        logger.warning("auth.account_failures_alert", failures=len(recent))


def register_failure(login: str, ip: str) -> None:
    now = _now()
    with _lock:
        for _, key, free_attempts in _keys(login, ip):
            _count_failure(key, free_attempts, now)
        _count_account_failure(login, now)


def reset(login: str, ip: str) -> None:
    """Après un succès : le couple compte + adresse repart à zéro, pas l'adresse seule."""
    with _lock:
        _counters.pop(f"ui:{_normalise(login)}|{ip}", None)


def clear() -> None:
    """Efface tous les compteurs (les tests)."""
    with _lock:
        _counters.clear()
        _account_failures.clear()
