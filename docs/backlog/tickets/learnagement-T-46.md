# learnagement#T-46 · Phase A : les règles vérifiées partout
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: in progress
- **Opened**: 2026-11-17
- **Effort**: M · **Owner**: — · **Due**: —
- **Origin**: architecture cible (`docs/architecture.md`)

Avant de déplacer quoi que ce soit, la machine vérifie les règles dans tous les langages, pour que
les phases suivantes se relisent vite. Rien n'est déplacé ici.

- [x] La charte compte aussi le `.php` et le `.js` ([FILE-SIZE]), budget au niveau actuel (6)
- [x] ruff (lint et mise en forme) et mypy sur `app/dashboards/`, dans le pre-commit et la CI ; la
  dette, règle par règle et module par module, dans `app/dashboards/pyproject.toml`
- [x] PHP-CS-Fixer et PHPStan sur `app/web/`, au niveau qui passe aujourd'hui, relevé ensuite
- [x] Prettier et ESLint sur le JS de `app/web/`
- [x] Les couches vérifiées : import-linter en Python, deptrac en PHP
- [x] `openapi.json` exporté et versionné, vérifié en CI (le workflow `api-contract.yml`
  d'ion-repo, avec une commande d'export FastAPI) ; les routes cassées détectées (oasdiff), à
  proposer à ion-repo s'il ne le fait pas ([REPORT-TO-ION-REPO]) : oasdiff tourne ici (job
  `api-breaking`, rapport de PR) ; déjà intégré dans `ion-repo` (`.github/workflows/api-contract.yml`,
  job `breaking`, commits `7d29d3c` et `59a7d86`)
- [x] Les hooks de pré-commit installés par `bootstrap.py`
- [x] `no-commit-to-branch` protège `main`, `develop`, `dev` et `prerelease` via `ion repo set protected_branches=develop,dev,prerelease` (fait dans learnagement#T-94)
- [x] La CI poste un commentaire par PR : règles, tests, routes cassées ou non, migrations,
  nouvelles dépendances
