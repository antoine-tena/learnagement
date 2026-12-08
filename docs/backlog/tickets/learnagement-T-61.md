# learnagement#T-61 · Reprendre dev : les tableaux de bord
- **Type**: task
- **Priority**: 🟠 important
- **Status**: done — branch feat/t61-dev-dashboards, since 2026-12-08
- **Opened**: 2026-12-08
- **Effort**: M · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/` sauf `Containerfile`, `container/`, `compose.yaml`, `.containerignore` ; migration non ; contrat d'API non
- **Origin**: `origin/dev` 44441b77

- [x] Ajout d'étudiants (`app15_etudiants_administratif.py`) et vérification des maquettes
      (`app16_maquette_administratif.py`) : des pages de `pages/`, sans préfixe dans le nom de
      fichier, clés d'URL de Flavien gardées
- [x] `auth.py` : sa vérification du jeton (refus de démarrer sans clé, 32 caractères au moins) ; le
      jeton vient toujours du cookie, jamais de l'URL
- [x] `main.py`, `core/logging.py`, les corrections des pages notes, stages, charges, modules, graphe
- [x] `test_app16_maquette_tools.py` porté, mêmes valeurs attendues
- [x] Les pages APC : Flavien les a retirées de `dev` à cause du poids du RAG, déjà sorti de l'image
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

À ajouter à `app/dashboards/README.md` (ou à la section des tableaux de bord) :

- Les tableaux de bord refusent de démarrer sans `JWT_SIGNING_KEY` (32 caractères au moins) ; un
  jeton sans expiration est refusé ; le jeton vient du cookie `lnm_token`, jamais de l'URL.
- Deux pages administratives en plus : « Gestion des étudiants » (`/administratif/app15_administratif`,
  ajout unitaire ou import JSON) et « Maquette vs fichier » (`app16_administratif`, au menu
  administratif et au menu enseignant : le backend ne répond qu'aux responsables de filière).
- Journal commun : `core/logging.py`.

## Bilan

| Commit source (dev) | Sort |
|---|---|
| `e878a4ee` proxy traefik | écarté : compose et conteneur, hors de ce ticket (T-59) |
| `cf94d49a` nettoyage, print vers log | reporté : `core/logging.py`, prints retirés des pages notes, stages, charges, modules, graphe, commentaires morts de `app_tools.py` |
| `86f38f58` requirements, domaine local | écarté : les dépendances sont dans `pyproject.toml` et `uv.lock` ; les montées (dash 4.5.0, pandas 3.1.1, gunicorn 27.0.1, numpy 2.5.5) passent par `ion repo update` |
| `21d65313`, `49695021` retrait d'apc | écarté : Flavien retire les pages APC pour le poids du RAG, déjà sorti de l'image ici ; elles restent (`apc20_hub` au registre et aux menus) |
| `6b6e9d6b` ajout d'étudiants | reporté : `pages/etudiants_administratif/`, `pages/etudiants_tools.py`, au registre (`app15_administratif`) ; les routes `/admin/etudiants/` et `/import` arrivent par T-58 |
| `c102d6c0` env et URL | partiel : `auth.py` (clé exigée, 32 caractères, `exp` obligatoire, sorties d'un callback comparées par appartenance, 204 gardé du fork) reporté ; `FRONT_PHP_URL`, `FRONT_NEXTAUTH_URL_URL` et `INSTANCE_URL` sans port restent à T-59 (le lanceur définit encore `INSTANCE_PROTOCOL` et `FRONT_PHP_PORT`, que `main.py` et la barre latérale lisent toujours) |
| `99ca5ddd` graphviz | déjà présent : `pydot` et `graphviz` de l'image (`Containerfile`, T-59) |
| `44441b77` vérification des maquettes | reporté : `pages/maquette_administratif/`, `pages/maquette_tools/`, `tests/test_maquette_tools.py` (mêmes valeurs attendues) ; menu enseignant aussi |
| `requirements-dev.txt` (deptry) | écarté : pas de `requirements*.txt` ici (uv) |

Corrections du fork gardées contre celles de dev : le jeton du cookie (pas de `jwt_token` dans
l'URL), la réponse 204 de la barrière (au lieu du 401 de dev, qui affichait une erreur au premier
chargement), la garde par rôle de `render_page_content`.
