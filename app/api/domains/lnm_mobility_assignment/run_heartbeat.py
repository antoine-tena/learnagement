"""Battement d'un lancement : tant que le processus vit, le lancement n'est pas tenu pour mort."""

import threading
from collections.abc import Iterator
from contextlib import contextmanager

import structlog

from models.user import User

from . import run_store

ASSIGNMENT_RUN_HEARTBEAT_SECONDS = 5

logger = structlog.get_logger(__name__)


def _beat(current_user: User, run_id: int, stopped: threading.Event) -> None:
    while not stopped.wait(ASSIGNMENT_RUN_HEARTBEAT_SECONDS):
        try:
            run_store.touch_run(current_user, run_id)
        except Exception:
            # Un battement manqué n'arrête pas le calcul : le suivant le rattrape.
            logger.warning("mobility.assignment_heartbeat_failed", run_id=run_id, exc_info=True)


@contextmanager
def keep_run_alive(current_user: User, run_id: int) -> Iterator[None]:
    stopped = threading.Event()
    heartbeat = threading.Thread(target=_beat, args=(current_user, run_id, stopped), daemon=True)
    heartbeat.start()
    try:
        yield
    finally:
        stopped.set()
        heartbeat.join()
