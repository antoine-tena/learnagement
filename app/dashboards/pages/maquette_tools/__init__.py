"""Comparaison d'un fichier JSON de maquette avec la maquette en base
(MAQUETTE_module → MAQUETTE_module_as_learning_unit → MAQUETTE_learning_unit → LNM_promo).

Format attendu du fichier : une liste d'objets
    {"filiere": "IDU", "statut": "FISA", "annee": 3,
     "ue": "UE501 SHES - Langues",
     "module": "Anglais (LANG510_PACYFISA)",
     "cm": null, "td": 37, "tp": null}
Le code du module est le dernier groupe entre parenthèses du champ « module ».

`parsing` et `comparison` sont purs (testables sans Dash ni backend) ; `backend` lit la maquette
en base par l'API.
"""

from .backend import get_maquette, load_maquettes
from .comparison import compare, summary
from .constants import ABSENT_BASE, ABSENT_FICHIER, ETATS, IDENTIQUE, MODIFIE, MODULE_NAME_MAX
from .parsing import decode_upload, normalize, parse_file, split_module, split_ue

__all__ = [
    "ABSENT_BASE",
    "ABSENT_FICHIER",
    "ETATS",
    "IDENTIQUE",
    "MODIFIE",
    "MODULE_NAME_MAX",
    "compare",
    "decode_upload",
    "get_maquette",
    "load_maquettes",
    "normalize",
    "parse_file",
    "split_module",
    "split_ue",
    "summary",
]
