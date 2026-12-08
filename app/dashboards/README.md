# Les tableaux de bord

Les tableaux de bord Dash, ouverts depuis le web avec le jeton LNM de l'utilisateur. Ils ne lisent
jamais la base : ils appellent l'API.

- `main.py` : l'application ; `main_app/` : sa mécanique (pages, connexion, serveur).
- `pages/` : une page par vue, avec son `_tools.py` ; les paquets pour les pages découpées.
- `apc_dash/` : l'approche par compétences, dont l'assistant qui lit les PDF (`polytech_rag/`).
- `clock.py` : la date du jour, à Paris.
- `Containerfile`, `container/`, `compose.yaml` : son conteneur, lancé par le lanceur.
- `core/logging.py` : le journal commun.

Ils refusent de démarrer sans `JWT_SIGNING_KEY` (32 caractères au moins) ; un jeton sans
expiration est refusé ; le jeton vient du cookie `lnm_token`, jamais de l'URL. Pages
administratives : « Gestion des étudiants » (`/administratif/app15_administratif`, ajout unitaire
ou import JSON) et « Maquette vs fichier » (`app16_administratif`, aussi au menu enseignant : l'API
ne répond qu'aux responsables de filière).

```bash
cd app/dashboards
uv run ruff check . && uv run mypy . && uv run pytest
```
