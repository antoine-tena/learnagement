"""`python Learnagement.py doctor` : dit pourquoi Learnagement ne démarre pas, sans rien changer.

Ce module se lit par un vieux Python : il dit alors quoi faire au lieu de planter. Le reste du
paquet n'utilise que la bibliothèque standard, pour marcher quand rien n'est installé.
"""

import sys

DOCTOR_MIN_PYTHON = (3, 11)
UV_INSTALL_URL = "https://docs.astral.sh/uv/getting-started/installation/"


def main() -> int:
    """Lance les contrôles ; le code de sortie est non nul s'il y a un problème bloquant."""
    if sys.version_info < DOCTOR_MIN_PYTHON:
        print(
            "[bloquant] Ce Python est trop ancien pour Learnagement. Installez uv "
            f"({UV_INSTALL_URL}), puis : uv run python Learnagement.py doctor"
        )
        return 1
    from launcher.doctor.report import run_doctor

    return run_doctor()
