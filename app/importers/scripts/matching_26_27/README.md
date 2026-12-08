# matching_26_27

Compare, pour un module, les heures de la maquette, celles saisies par l'enseignant dans Learnagement
et celles de l'emploi du temps ADE. Les scripts ne lisent que des fichiers locaux et n'écrivent pas
en base. Les fichiers lus et écrits sont dans `../scrapped_data/` et `../snapshots/`, que git ignore :
un export de la base contient des noms, il ne se commite jamais.

Lancer depuis ce dossier (`cd app/importers/scripts/matching_26_27`), les scripts s'importent entre
eux ; matplotlib et dash se demandent à `uv run --with` (`--with matplotlib`, `--with dash`).

| Script | Lit | Fait |
| --- | --- | --- |
| `get_maquette.py` | `../scrapped_data/idu_maquette.json` (`scrape_maquette.py`), `h_maquette.json` | `get_maquette_verDirect(code)` et `get_maquette_verCompiled(code)` : les heures CM, TD, TP d'un module. |
| `get_lessons.py` | le dernier `../snapshots/IDU/*/edt.json` (`ical2json.py`) | `get_lessons(code)` : les séances d'un module (type, début, durée) ; `INFO732_IDU` devient `INFO732`. |
| `matching_maquette_EDT.py` | les deux précédents | Affiche les heures de la maquette et la somme des séances de l'emploi du temps pour un module (`INFO732_IDU` en dur). |
| `visu_edt_maquette.py` | `idu_maquette.json` | Écrit `h_maquette.json` : les heures de chaque module de la maquette. |
| `visu_barchart.py` | `../scrapped_data/learnagement.json` (export de la base) | Un graphique matplotlib, `visus/graph.png`. |
| `matching_maq_maqprof.py` | `learnagement.json`, `idu_maquette.json` | Les heures attribuées à un enseignant (`PROF_ID`, `DB_MODULE_CODE`, `MAQUETTE_MODULE_CODE` en tête du fichier) contre la maquette, en texte. |
| `visu_maq_maqprof.py` | `matching_maq_maqprof.py` | Page Dash (port 8051) : maquette contre heures de l'enseignant. |
| `visu_maq_maqprof_edt.py` | `matching_maq_maqprof.py`, `get_lessons.py` | Page Dash (port 8052) : maquette, heures de l'enseignant et emploi du temps. |
