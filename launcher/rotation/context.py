"""L'instance dont on change les secrets : ses anciennes et ses nouvelles valeurs."""

import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class RotationContext:
    """`engine` : la commande du moteur ; `notes` : l'état à rendre si on revient en arrière."""

    engine: list[str]
    env_name: str
    containers: list[str]
    old: dict[str, str]
    new: dict[str, str]
    notes: dict[str, str] = field(default_factory=dict)
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run
    root: Path = Path(".")

    @property
    def instance(self) -> str:
        return self.old["INSTANCE_NAME"]

    def candidates(self, key: str) -> list[str]:
        """Les valeurs qu'un service peut avoir : l'ancienne, ou la nouvelle à moitié posée."""
        return [values[key] for values in (self.old, self.new) if values.get(key)]

    def target(self, key: str, is_new: bool) -> str:
        return (self.new if is_new and key in self.new else self.old)[key]
