# learnagement#T-94 · Une version de Python, de Node et de PostgreSQL pour tout le repo
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress
- **Opened**: 2026-12-12
- **Effort**: M · **Owner**: — · **Due**: — · **Session**: claude sonnet medium, chore/t94-versions
- **Touches**: `pyproject.toml` et `uv.lock` de chaque composant, `.python-version`, `.nvmrc`, `Containerfile`, `deploy/compose/`, `.github/workflows/ci.yml`, `.copier-answers.yml` ; migration non ; contrat d'API non
- **Origin**: inventaire du 2026-12-12 ; bloque `ion repo set protected_branches=develop,dev,prerelease`

Les versions divergent d'un composant à l'autre (relevé du 2026-12-12) :
- Python : `requires-python` à `>=3.12` (4 fois), `>=3.13` (1), `>=3.14` (6) ; images
  `python:3.13-slim` (3) et `python:3.14` (10) ; un seul `.python-version` (`app/api/`, 3.14).
- Node : `.nvmrc` à 24 (`app/web/`, `lab/javascript/nextjs/`) ; images `node:22-alpine` (3),
  `node:26-alpine` et `node:26-bookworm-slim` (3).
- Bases : `mysql:8.4` en service, `postgres:17-alpine` déjà présent ; la migration vers
  PostgreSQL est décidée (`docs/adr/`).

Tant qu'elles divergent, `ion repo set protected_branches=develop,dev,prerelease` (ajouter
`develop` aux branches de Flavien) ne passe pas :
- Cause exacte observée le 2026-12-12 : (1) `ion repo set` met à jour le gabarit `ion-repo` vers
  `v0.4.15-414-ge208810`, qui ajoute `[bans.stack-versions]` (`charter versions`) et entraîne un
  conflit de fusion dans `.pre-commit-config.yaml` (hook `eslint`) ; (2) `charter versions` échoue
  tant que Python (3.13 vs 3.14), Node.js (22 vs 24 vs 26) divergent et que PostgreSQL manque dans
  `docs/versions.md`.
- Après alignement et résolution du conflit `.pre-commit-config.yaml`, `charter versions` et
  `ion repo check --all --tests` passent au vert (hors construction des images conteneurs, déléguée
  à la vérification runtime).

- [x] `docs/versions.md` : une ligne par outil, la version cible, sa fin de support (source
      officielle vérifiée, pas de mémoire), où elle est écrite ; lié depuis `docs/README.md`
- [x] Python **3.14** partout : `requires-python = ">=3.14"`, `.python-version` par composant,
      images `python:3.14-slim` épinglées par digest, `uv lock` refait
- [x] Node : **26** (Active LTS depuis 2026-10-28, EOL 2029-04-30) dans chaque `.nvmrc`, image
      épinglée par digest et `engines` de `package.json`
- [x] PostgreSQL : **17** (seule majeure, épinglée par digest dans `deploy/compose/glitchtip_postgres.yml`,
      EOL 2029-11-08) ; MySQL reste **8.4** jusqu'à learnagement#T-39
- [x] CI (`ci.yml`, `pr-report.yml`) lit les mêmes fichiers (`.python-version` via `uv`, `.nvmrc`
      via `node-version-file`)
- [x] `ion repo set protected_branches=develop,dev,prerelease` appliqué ; `.copier-answers.yml` et
      `.pre-commit-config.yaml` à jour (`main`, `develop`, `dev`, `prerelease`)
- [x] `ion repo check --all --tests` vert (tests de construction d'images Podman restants pour la
      vérification runtime)

## Tests attendus
| Cas | Attendu |
|---|---|
| `grep -r requires-python --include=pyproject.toml` | une seule valeur, `>=3.14` |
| `grep -rE "python:3\.1[0-3]|node:2[02]-" app deploy lab .github` | rien |
| Chaque image construite (`api`, `dashboards`, `web`, `nextjs`, `importers`) | construit et démarre, sonde verte |
| `ion repo set protected_branches=develop,dev,prerelease` | réussit ; un commit direct sur `develop` est refusé par le garde de branche |
