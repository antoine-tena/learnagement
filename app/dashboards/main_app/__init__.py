"""Paquet support du point d'entrée Dash (main.py)."""

from .legal_links import render_legal_links
from .registry import build_menu_items, icon_map, import_apps
from .server_runner import run_server
from .sidebar import LOGO, render_sidebar

__all__ = [
    "LOGO",
    "build_menu_items",
    "icon_map",
    "import_apps",
    "render_legal_links",
    "render_sidebar",
    "run_server",
]
