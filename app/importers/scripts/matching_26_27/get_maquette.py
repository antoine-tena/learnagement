### lit scrapped_data/idu_maquette.json (scrape_maquette.py) et h_maquette.json (visu_edt_maquette.py), dans le dossier parent
"""
Récupérer les heures de maquette d'un module spécifique à partir de son code
Renvoie un json de format : {"cm", "td", "tp", "contact_total"}
"""

import json
from pathlib import Path

from learnagement_scraping import _rust

# exemple d'utilisation : donner le code d'un module à l'une des versions des fonctions
# name_module = "MATH501_PACY"

dossier_json = Path(__file__).resolve().parents[1] / "scrapped_data"
path_maq_json = dossier_json / "idu_maquette.json"
path_h_json = dossier_json / "h_maquette.json"

#### version 1 : chercher une maquette à partir du fichier json complet des maquettes idu_maquette.json
def get_maquette_verDirect(name_maq):
    return json.loads(_rust.get_maquette_direct_json(path_maq_json.read_text(encoding="utf-8"), name_maq))

#print(get_maquette_verDirect(name_module))


#### version 2 : chercher une maquette à partir du fichier json simplifié par visu_edt_maquette.py
def get_maquette_verCompiled(name_maq):
    return json.loads(_rust.get_maquette_compiled_json(path_h_json.read_text(encoding="utf-8"), name_maq))

#print(get_maquette_verCompiled(name_module))
