# learnagement#T-93 · Reprendre les 53 commits de `upstream/dev` dans la structure du fork
- **Type**: task
- **Priority**: 🟠 important
- **Status**: in progress — branch chore/t93-upstream-sync, since 2026-12-12
- **Opened**: 2026-12-12
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high, chore/t93-upstream-sync
- **Touches**: tous les dossiers (`launcher/`, `app/api/`, `app/web/`, `app/dashboards/`, `app/importers/`, `database/migrations/`, `deploy/`) ; migration oui ; contrat d'API oui (nouvelles routes de Flavien)
- **Origin**: synchro du 2026-12-12 ; `git log develop..upstream/dev` : 53 commits depuis `0b17a19b` (2026-11-06), 241 fichiers ; essai de fusion : 132 conflits

Le fork reprend les avancées de Flavien à chaque synchro (`CLAUDE.md`, Notes) : `upstream/dev`
se fusionne dans `develop`. Depuis la base commune, `dev` a corrigé des bugs, ajouté des
fonctions (stages par filière, ajout d'étudiants, contrôle de maquette, endpoint de graphe,
hash des mots de passe des bêta-testeurs) et rendu le SQL compatible PostgreSQL. Ses chemins
sont restés les anciens : chaque changement doit atterrir à sa place dans le fork.

Remotes : `origin` = le fork `antoine-tena/learnagement`, `upstream` = Flavien ; la branche
d'intégration est `develop`.

## Règle de résolution
- **Comportement** de Flavien (correctif, fonction, route, requête SQL, colonne) : repris.
- **Structure** du fork (chemins, découpage en modules, `launcher/`, nommage du glossaire) : gardée.
- **Conception** en désaccord (système de `.env`, sauvegarde, jeton dans l'URL, `docker.py` à
  la racine, dossier `tests/` racine) : le fork garde la sienne, le correctif de Flavien y est
  porté s'il corrige un vrai défaut ; l'écart est noté dans learnagement#T-95, #T-96 ou #T-97.
- **Retrait temporaire de l'APC** (`49695021`, `21d65313`) : non repris, le fork garde l'APC ;
  le noter dans le rapport.

## Correspondance des chemins
`docs/moved.md` donne la dernière étape ; `upstream/dev` porte les noms d'avant même celle-là :
`backend_python/` → `app/api/`, `front_PHP/` → `app/web/`, `front_DashPlotly/` →
`app/dashboards/`, `front_NextJS/` → `lab/javascript/nextjs/`, `scrapping/` →
`app/importers/`, `db/sql/` → `database/migrations/`, `docker/` → `deploy/` et les
`Containerfile` de chaque application, `Learnagement.py`, `env.py`, `config.py`,
`docker_compose.py`, `git.py`, `tools.py` à la racine → `launcher/`, `Doc/` → `docs/`.
`git log --follow` sur le fichier du fork retrouve son ancêtre.

## Étapes
- [ ] Branche depuis `develop` à jour ; `git merge --no-ff upstream/dev` (jamais de rebase,
      l'historique de Flavien reste)
- [ ] Conflits résolus par lots, un commit de résolution final ; noter dans le rapport chaque
      fichier où le choix n'était pas évident
- [ ] Fichiers créés par Flavien aux anciens chemins (`db_backup.py`, `docker.py`, `tests/`,
      `.dockerignore`, `requirements-dev.txt`) : rangés dans la structure du fork ou écartés ;
      aucun `requirements*.txt` ni `.dockerignore` ne reste ([UV-PODMAN] : `.containerignore`, `uv add`)
- [ ] **Migrations** : les numéros de Flavien (`V0.4.0_…`, `V0.5.0_migration_step_2_postgre`,
      corrections de noms de base et de clés primaires) contre ceux du fork (`V0.4.4` à `V0.4.6`) :
      un ordre Flyway unique, sans version en double ni migration déjà appliquée réécrite ;
      commit de migration séparé de la logique ([COMMITS])
- [ ] Nouvelles routes de l'API : `app/api/openapi.json` et `api.d.ts` régénérés
      (`ion repo contract`), jamais résolus à la main
- [ ] `docs/moved.md` : une ligne pour les anciens noms de `upstream/dev` ; README et carte du repo
      si un dossier ou une commande change
- [ ] `ion repo check` vert sur la branche

## Tests attendus
| Cas | Attendu |
|---|---|
| `git log develop..HEAD` après fusion | contient les 53 commits de `upstream/dev` |
| `git diff upstream/dev HEAD -M --stat` sur un correctif de Flavien (`a2a07b23`, `244cf1d3`, `f5e56d75`) | le changement est présent au nouveau chemin |
| Base neuve, `flyway migrate` | toutes les migrations passent, dans l'ordre, sans doublon |
| Base existante en `V0.4.6` (copie de données fictives) | migre jusqu'à la dernière version, données intactes |
| Suites pytest (`app/api`, `app/dashboards`, `app/importers`, `launcher`) et `pnpm --dir app/web test` | vertes, tests de Flavien compris |
| `grep -r "jwt_token=" app lab` | rien (le jeton ne revient pas dans l'URL) |
