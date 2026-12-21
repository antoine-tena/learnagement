"""États, volumes horaires et colonnes de la comparaison de maquette."""

import re

# États d'une ligne de comparaison (ordre d'affichage)
IDENTIQUE = "Identique"
MODIFIE = "Modifié"
ABSENT_BASE = "Absent de la base"
ABSENT_FICHIER = "Absent du fichier"
ETATS = [MODIFIE, ABSENT_BASE, ABSENT_FICHIER, IDENTIQUE]

HOURS = (("cm", "hCM", "CM"), ("td", "hTD", "TD"), ("tp", "hTP", "TP"))
HOURS_TOLERANCE = 0.01
# Tailles des colonnes en base : un libellé plus long du fichier est tronqué à l'import
MODULE_NAME_MAX = 80  # MAQUETTE_module.nom
UE_NAME_MAX = 50  # MAQUETTE_learning_unit.learning_unit_name

CODE_RE = re.compile(r"\(([A-Za-z0-9_\-]+)\)\s*$")
UE_RE = re.compile(r"^\s*(UE\w+)\s*(.*)$", re.IGNORECASE)

COLUMNS = [
    "etat",
    "ecarts",
    "filiere",
    "statut",
    "annee",
    "code_module",
    "ue_fichier",
    "ue_base",
    "nom_fichier",
    "nom_base",
    "cm_fichier",
    "cm_base",
    "td_fichier",
    "td_base",
    "tp_fichier",
    "tp_base",
]
