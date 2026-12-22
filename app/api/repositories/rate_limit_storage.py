"""Le stockage en base de la limite de débit, au format de la bibliothèque `limits`."""

import time
from typing import override

from limits.storage import Storage
from sqlalchemy.exc import SQLAlchemyError

from core.counter_keys import counter_key
from repositories import throttle_counters

RATE_COUNTER_KIND = "rate"
RATE_LIMIT_STORAGE_SCHEME = "learnagement-db"


class DatabaseRateLimitStorage(Storage):
    """Compteurs à fenêtre fixe, partagés par les processus de l'API.

    Une erreur SQL remonte : `slowapi` compte alors en mémoire, jusqu'à ce que `check` réussisse.
    """

    # Attribut déclaré tel par `Storage`, lu par son registre à la création de la classe.
    STORAGE_SCHEME = [RATE_LIMIT_STORAGE_SCHEME]  # noqa: RUF012

    @property
    @override
    def base_exceptions(self) -> type[Exception]:
        return SQLAlchemyError

    @override
    def incr(self, key: str, expiry: int, amount: int = 1) -> int:
        return throttle_counters.add_hits(
            counter_key(RATE_COUNTER_KIND, key),
            now=time.time(),
            ttl_seconds=expiry,
            amount=amount,
        )

    @override
    def get(self, key: str) -> int:
        hashed_key = counter_key(RATE_COUNTER_KIND, key)
        return throttle_counters.read_window(hashed_key, time.time())[0]

    @override
    def get_expiry(self, key: str) -> float:
        hashed_key = counter_key(RATE_COUNTER_KIND, key)
        return throttle_counters.read_window(hashed_key, time.time())[1]

    @override
    def check(self) -> bool:
        try:
            throttle_counters.check_table()
        except SQLAlchemyError:  # `slowapi` le journalise et reste en mémoire
            return False
        return True

    @override
    def reset(self) -> int | None:
        throttle_counters.forget_kind(RATE_COUNTER_KIND)
        return None

    @override
    def clear(self, key: str) -> None:
        throttle_counters.forget(counter_key(RATE_COUNTER_KIND, key))
