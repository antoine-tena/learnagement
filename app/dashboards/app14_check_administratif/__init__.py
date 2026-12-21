"""Paquet de la page Check de l'administratif."""
from .collapses import register_collapses
from .layout import app14_administratif_layout
from .permission_tree import register_permission_tree
from .tables import register_tables


######################################
# Callbacks
######################################

def register_callbacks(app):
    register_collapses(app)
    register_tables(app)
    register_permission_tree(app)
