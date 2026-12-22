"""Des étapes qui se défont : une panne au milieu rend l'instance à son état d'avant."""

import logging
import signal
from collections.abc import Callable
from dataclasses import dataclass

from launcher.rotation.errors import IncompleteRevertError

logger = logging.getLogger(__name__)


def _nothing() -> None:
    return None


@dataclass(frozen=True)
class Step:
    """`apply` et `revert` se rejouent sans dommage, même après une application partielle.

    `check` s'assure, avant tout changement, que l'ancien secret ouvre bien le service.
    """

    label: str
    apply: Callable[[], None]
    revert: Callable[[], None]
    check: Callable[[], None] = _nothing
    verify: Callable[[], None] = _nothing


def revert_steps(steps: list[Step]) -> None:
    """Défait les étapes, la dernière d'abord ; un Ctrl+C ne coupe pas le retour."""
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    failed = []
    try:
        for step in reversed(steps):
            try:
                step.revert()
            except Exception as error:  # les autres étapes doivent quand même être défaites
                logger.error("Retour impossible (%s) : %s", step.label, error)
                failed.append(step.label)
    finally:
        signal.signal(signal.SIGINT, previous)
    if failed:
        raise IncompleteRevertError(
            f"Retour incomplet : {', '.join(failed)}. Relancez rotate-secrets, qui reprend le "
            "retour à l'état d'avant."
        )


def apply_steps(steps: list[Step]) -> None:
    """Applique puis vérifie chaque étape ; à la moindre panne, tout revient."""
    started: list[Step] = []
    try:
        for step in steps:
            logger.info("Changement : %s", step.label)
            started.append(step)
            step.apply()
        for step in steps:
            step.verify()
    except BaseException:  # Ctrl+C compris : on défait, puis l'erreur repart
        logger.error("Panne : retour à l'état d'avant")
        revert_steps(started)
        raise
