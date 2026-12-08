# learnagement#T-61 · Reprendre dev : les tableaux de bord
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-08
- **Effort**: M · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/` sauf `Containerfile`, `container/`, `compose.yaml`, `.containerignore` ; migration non ; contrat d'API non
- **Origin**: `origin/dev` 44441b77

- [ ] Ajout d'étudiants (`app15_etudiants_administratif.py`) et vérification des maquettes
      (`app16_maquette_administratif.py`) : des pages de `pages/`, sans préfixe dans le nom de
      fichier, clés d'URL de Flavien gardées
- [ ] `auth.py` : sa vérification du jeton (refus de démarrer sans clé, 32 caractères au moins) ; le
      jeton vient toujours du cookie, jamais de l'URL
- [ ] `main.py`, `core/logging.py`, les corrections des pages notes, stages, charges, modules, graphe
- [ ] `test_app16_maquette_tools.py` porté, mêmes valeurs attendues
- [ ] Les pages APC : Flavien les a retirées de `dev` à cause du poids du RAG, déjà sorti de l'image
      ici ; elles restent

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

## Bilan
