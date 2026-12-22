"""`python Learnagement.py rotate-secrets` : changer tous les secrets de l'instance."""

from launcher.rotation.command import run_rotation
from launcher.rotation.errors import RotationError

__all__ = ["RotationError", "run_rotation"]
