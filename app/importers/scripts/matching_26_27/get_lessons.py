
import json
from pathlib import Path

from learnagement_scraping import _rust


# exemple d'utilisation : donner le code d'un module à l'une des versions des fonctions
def adjust_name_module(name_module):
    """
    name_module : string, the code name of a module, example : "INFO732_IDU" (name taken from the code used in idu_maquette.json)
    Returns the appropriate name to search through edt.json, example : "INFO732"
    """
    return _rust.adjust_name_module(name_module)

#name_module = adjust_name_module("INFO732_IDU") # exemple

snapshots_path = Path(__file__).resolve().parents[1] / "snapshots" / "IDU"  # sorties de ical2json.py
path_edt_json = sorted(snapshots_path.glob("*/edt.json"))[-1]

#### chercher tous les cours du module demandé dans le fichier edt.json
def get_lessons(name_maq):
    return json.loads(_rust.get_lessons_json(path_edt_json.read_text(encoding="utf-8"), name_maq))

#print(get_lessons(name_module))
