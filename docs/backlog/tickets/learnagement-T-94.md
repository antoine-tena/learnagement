# learnagement#T-94 · Une version de Python, de Node et de PostgreSQL pour tout le repo
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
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
`develop` aux branches de Flavien) ne passe pas : le vérifier en premier et noter la cause
exacte ici.

- [ ] `docs/versions.md` : une ligne par outil, la version cible, sa fin de support (source
      officielle vérifiée, pas de mémoire), où elle est écrite ; lié depuis `docs/README.md`
- [ ] Python **3.14** partout : `requires-python = ">=3.14"`, `.python-version` par composant,
      images `python:3.14-slim` épinglées par digest, `uv lock` refait
- [ ] Node : la LTS active à la date du ticket (26 si sa LTS est confirmée, sinon 24) dans
      chaque `.nvmrc`, image et `engines` de `package.json`
- [ ] PostgreSQL : une seule majeure (la plus récente supportée par l'image officielle et par
      Flyway), épinglée par digest ; MySQL reste 8.4 jusqu'à la migration
- [ ] CI (`ci.yml`) lit les mêmes fichiers (`python-version-file`, `node-version-file`)
- [ ] `ion repo set protected_branches=develop,dev,prerelease` passe ; `.copier-answers.yml` à jour
- [ ] `ion repo check --all --tests` vert ; README si une commande d'installation change

## Tests attendus
| Cas | Attendu |
|---|---|
| `grep -r requires-python --include=pyproject.toml` | une seule valeur, `>=3.14` |
| `grep -rE "python:3\.1[0-3]|node:2[02]-" app deploy lab .github` | rien |
| Chaque image construite (`api`, `dashboards`, `web`, `nextjs`, `importers`) | construit et démarre, sonde verte |
| `ion repo set protected_branches=develop,dev,prerelease` | réussit ; un commit direct sur `develop` est refusé par le garde de branche |
