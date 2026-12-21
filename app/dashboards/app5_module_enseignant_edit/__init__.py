"""Paquet de la page de mise à jour des modules."""
from .layout import app5_enseignant_edit_layout
from .sequencage import register_sequencage
from .sequences import register_sequences
from .sessions import register_sessions


#
# CallBack
#

def register_callbacks_edit(app):
    register_sequencage(app)
    register_sequences(app)
    register_sessions(app)
