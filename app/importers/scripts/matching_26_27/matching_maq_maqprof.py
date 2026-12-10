import json
from pathlib import Path

from learnagement_scraping import _rust

ROOT = Path(__file__).resolve().parents[1]  # app/importers/scripts
DB_PATH = ROOT / "scrapped_data" / "learnagement.json"
MAQUETTE_PATH = ROOT / "scrapped_data" / "idu_maquette.json"

# PROF_ID = "16"
# DB_MODULE_CODE = "INFO731_IDU"
# MAQUETTE_MODULE_CODE = "INFO731_IDU"

PROF_ID = "8"
DB_MODULE_CODE = "INFO732"
MAQUETTE_MODULE_CODE = "INFO732_IDU"

_result = json.loads(
    _rust.compute_prof_hours_json(
        DB_PATH.read_text(encoding="utf-8"),
        MAQUETTE_PATH.read_text(encoding="utf-8"),
        PROF_ID,
        DB_MODULE_CODE,
        MAQUETTE_MODULE_CODE,
    )
)

prof = {"prenom": _result["prof_prenom"], "nom": _result["prof_nom"]}
maquette_module = {"code": _result["maquette_code"], "titre": _result["maquette_titre"]}
heures_prof = _result["heures_prof"]
heures_maquette = _result["heures_maquette"]

print(f"Professeure : {prof['prenom']} {prof['nom']} (id {PROF_ID})")
print(f"Module maquette : {maquette_module['code']} — {maquette_module['titre']}")

for type_cours, cle_maquette in [
    ("CM", "cm"),
    ("TD", "td"),
    ("TP", "tp"),
]:
    attendu = float(heures_maquette.get(cle_maquette) or 0)
    attribue = heures_prof[type_cours]
    print(
        f"{type_cours} : maquette={attendu:g} h, "
        f"attribué à la prof={attribue:g} h, "
        f"écart={attribue - attendu:+g} h"
    )
