# Versions de la pile

Une version par composant, la même partout où elle est déclarée : `Containerfile`, compose, CI,
`.nvmrc`, `.python-version`, `engines` et `pyproject.toml`. Ce tableau est la référence à lire
avant de répondre « quelle version tourne ? ».

**Monter une version** : changer toutes ses sources **et** ce tableau dans le même commit.
`charter versions` compare les sources entre elles et avec ce tableau ; il tourne avant chaque
commit (crochet `versions` de `.pre-commit-config.yaml`) et en CI (job `charter`). Un écart fait
échouer les deux. Le tableau retient la version majeure (majeure.mineure pour Python) : une montée
mineure de Dependabot passe sans le toucher.

| Composant | Version | Fin de support | Source officielle | Fichiers |
|---|---|---|---|---|
| Python | 3.14 | 2030-10 | [PEP 745 / devguide.python.org](https://devguide.python.org/versions/) | `pyproject.toml`, `.python-version`, `Containerfile`, `deploy/compose/ade_ical_sync.yml`, `.github/workflows/ci.yml` |
| Node.js | 26 | 2029-04-30 (Active LTS depuis 2026-10-28) | [nodejs/release](https://github.com/nodejs/release#release-schedule) | `.nvmrc`, `package.json` (`engines`), `Containerfile`, `.github/workflows/ci.yml`, `.github/workflows/pr-report.yml` |
| PostgreSQL | 17 | 2029-11-08 | [postgresql.org/support/versioning](https://www.postgresql.org/support/versioning/) | `deploy/compose/glitchtip_postgres.yml`, `deploy/compose/data_postgres.yml` (cible unique ; migration T-39) |
| MySQL | 8.4 | 2029-04-30 (Premier) / 2032-04-30 (Extended) | [Oracle Lifetime Support / endoflife.date](https://endoflife.date/mysql) | `deploy/compose/data_mysql.yml`, `deploy/backup/Containerfile`, `deploy/kubernetes/base/mysql.yaml` (conservé jusqu'à T-39) |
