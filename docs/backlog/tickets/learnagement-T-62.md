# learnagement#T-62 · Reprendre la comparaison maquette, heures saisies, emploi du temps
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: done on branch feat/t62-matching-maquette (not merged)
- **Opened**: 2026-12-08
- **Effort**: S · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/importers/` ; migration non ; contrat d'API non
- **Origin**: `origin/feature/matching_ical_maquette` 2806c824 (maxencels576, xio)

Source figée : `git log --no-merges 2806c824 --not 44441b77 6b6d3f62` (3 commits, 9 fichiers) ; une
partie de `matching_26_27/` est déjà dans `app/importers/scripts/`.

- [x] Les scripts de `matching_26_27/` à jour dans `app/importers/scripts/matching_26_27/`, chemins
      adaptés, et le changement de `scrapping/scrape_maquette.py`
- [x] Aucune donnée exportée de la base n'est commitée ; les fichiers lus restent dans un dossier ignoré
- [x] Le README du dossier dit ce que fait chaque script et ce qu'il lit

## Règles communes du report
- Source figée : `origin/dev` au commit `44441b77`, base commune `0b17a19b`. Lire le changement par
  `git diff 0b17a19b 44441b77 -- <ancien chemin>` et `git log 0b17a19b..44441b77 -- <ancien chemin>` ;
  correspondance des chemins : `docs/moved.md` (`backend_python/` → `app/api/`, `front_PHP/` →
  `app/web/`, `front_DashPlotly/` → `app/dashboards/`, `docker/`, `docker_compose.py`, `env.py`,
  `config.py`, `Learnagement.py` → `launcher/` et `deploy/`).
- Reporter le comportement, pas le texte : dans les fichiers découpés du fork, avec ses règles.
  Deux corrections du même défaut : garder la plus sûre, sans perdre un cas couvert par l'autre.
- Une route, un champ JSON, une clé d'URL ou une variable d'environnement de Flavien garde son nom.
- Chaque commit cite sa source dans son corps : `Repris de <sha> (<auteur>).`
- Ne pas toucher au `README.md` ni au `CLAUDE.md` de la racine : écrire les lignes à y ajouter dans
  la section « Pour le README » de ce ticket, l'orchestrateur les y met.
- Finir par la section « Bilan » de ce ticket : chaque commit source concerné, reporté, déjà
  présent (où) ou écarté (pourquoi). Rien n'est écarté en silence.

## Pour le README

- Section `app/importers/scripts/` : `matching_26_27/` compare les heures de la maquette, celles
  saisies par l'enseignant (export de la base) et l'emploi du temps ; détail dans son README.
- Les sorties des scripts vont dans `app/importers/scripts/scrapped_data/` (ignoré) ;
  `scrape_maquette.py` y écrit `idu_maquette.json` par défaut au lieu du dossier courant.
- `CLAUDE.md`, carte du repo, ligne `app/importers/scripts/` : ajouter `matching_26_27/` (comparaison
  maquette, heures saisies, emploi du temps ; pages Dash) et `scrapped_data/` (sorties, ignoré).

## Bilan
- `eebd3ced` (xio) : reporté, `matching_maquette_EDT.py` (nouveau) ; ses imports `get_lessons` et
  `get_maquette` sont repris tels quels.
- `711299b4` (maxencels576) : reporté. `get_maquette.py`, `visu_barchart.py`, `visu_edt_maquette.py`
  lisent et écrivent dans `scrapped_data/` ; `scrape_maquette.py` : sortie par défaut
  `scrapped_data/idu_maquette.json` et création du dossier, dans le `scrape_maquette.py` découpé du fork.
  Écart : le gros bloc commenté de `visu_edt_maquette.py` (« FULL IA ») est supprimé, comme dans la source.
- `2806c824` (maxencels576) : reporté. `matching_maq_maqprof.py`, `visu_maq_maqprof.py`,
  `visu_maq_maqprof_edt.py` (nouveaux) ; `get_lessons.py` normalise le code (`_IDU`, `_PACY`) et
  n'imprime plus à l'import.
- Chemins : `scrapping/` devient `app/importers/scripts/` ; l'export de la base `learnagement.json`
  se range dans `scrapped_data/` (ignoré par `.gitignore`, comme les `.json` et `.png` du dossier).
- Données : rien de réel dans la source (seuls des identifiants `PROF_ID = "8"`, codes de module).
  Les scripts affichent à l'exécution le nom de l'enseignant lu dans l'export local : jamais commité.
- Ajouts hors source : `matching_26_27/README.md`, ligne du tableau de `scripts/README.md`.
