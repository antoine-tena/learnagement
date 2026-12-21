"""Ce qu'un contrôle a trouvé : une phrase, et la commande qui règle le problème."""

from dataclasses import dataclass
from enum import StrEnum


class Level(StrEnum):
    OK = "ok"
    WARNING = "attention"
    BLOCKING = "bloquant"


@dataclass(frozen=True)
class Finding:
    level: Level
    message: str
    fix: str = ""
    details: tuple[str, ...] = ()
