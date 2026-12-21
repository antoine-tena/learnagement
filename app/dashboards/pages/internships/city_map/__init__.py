"""La carte des stages, réservée au personnel : l'API n'y met que les filières du lecteur."""

from .callbacks import register_callbacks
from .layout import map_layout

__all__ = ["map_layout", "register_callbacks"]
