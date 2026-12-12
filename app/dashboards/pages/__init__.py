"""Pages des tableaux de bord, rangées par domaine du glossaire."""

# Réexports temporaires pour dependances_new.py (en cours de suppression dans T-49c).
from .curriculum import dependencies_data as dependances_tools
from .curriculum import modules_data as modules_tools

__all__ = ["dependances_tools", "modules_tools"]
