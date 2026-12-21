# learnagement#T-92 · La CI complète tourne une fois sur le fork
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: blocked — en attente de correctifs dans `antoine-tena/ion-repo` et d'arbitrages `gitleaks` / `OSV-Scanner (Cargo)` (fix `/dev/null` ADE iCal posé sur `fix/t92-ci-local`, à relancer en E2E après merge)
- **Opened**: 2026-12-11
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: mail à Flavien du 2026-12-11 ; au 2026-12-10, `ci.yml` n'avait aucune exécution

La CI complète ne part que d'une branche `release/**` : elle n'a jamais tourné.

- [x] La lancer sans publier de version (déclenchement à la main via `workflow_dispatch`), après learnagement#T-90
- [ ] Corriger chaque rouge ; ce qui vient d'ion-repo se corrige là-bas

## Exécution sur le fork (`antoine-tena`)
- Dernier run : https://github.com/antoine-tena/learnagement/actions/runs/48792455691
- **10 jobs verts** : `importers`, `dashboards`, `backend-layers`, `web-php`, `web-js / pnpm`, `frontend / pnpm`, `images (api)`, `images (dashboards)`, `images (web)`, `charter / charter`, `api-contract / breaking`.
- **Correctifs locaux déjà posés** : `workflow_dispatch:` et `systemctl --user start podman.socket` dans `.github/workflows/ci.yml`, `app/web/.nvmrc`, exclusion `^service/` pour mypy dans `app/assistant/pyproject.toml`, 5 corrections mypy dans `app/dashboards/`, `-h 127.0.0.1` dans `launcher/db_client.py` (Flyway passe désormais sur E2E), ajout de `pytest-cov` en dépendance dev dans `app/assistant/` (couverture de branches 89 %), ajout de tests unitaires dans `app/api/tests/` (`test_mobility_algorithm.py`, `test_user_loader.py`) faisant passer la couverture de branches de `app/api/` de 77,12 % à **81,33 %** (`--cov-fail-under=80` vert), et réapplication de `42e5f090` sur `fix/t92-ci-local` (`ADE_ICAL_LINKS_FILE=/dev/null` dans `deploy/env.skeleton` et `launcher/e2e.py`, test de régression dans `launcher/tests/test_e2e.py` ; `launcher/tests/` : 267/267 verts).
- **Vérification locale `ci.yml` (2026-12-21)** : YAML valide (14 jobs), tous les répertoires/lockfiles/Containerfiles/scripts référencés existent (`uv.lock`, `Cargo.lock`, `composer.lock`, `deptrac.yaml`, `tests/run.php`, `openapi.json`, scripts `pnpm` `lint`/`build`/`format:check`, CLI `Learnagement.py e2e --mode`), aucun appel SQL natif dans `app/web/`, `cargo fmt --check` OK. Non exécutés localement : `web-php` (`php`/`composer` absents), `e2e` complet et `images` (`podman`).

## Blocages restants (externes / hors périmètre)
1. **`antoine-tena/ion-repo/.github/workflows/python.yml`** (`backend / python` et `assistant / python`) :
   - Nom d'artefact invalide `app/api-coverage` (contient `/`).
   - ~~Impose `--cov --cov-branch --cov-fail-under=80`~~ : résolu côté dépôt (`app/api/` à 81,33 % de couverture de branches ; `pytest-cov` ajouté dans `app/assistant/` à 89 %).
2. **`antoine-tena/ion-repo/.github/workflows/api-contract.yml`** (`api-contract / contract`) :
   - `pnpm/action-setup` échoue avec `No pnpm version is specified` même avec `generate: "false"`.
3. **`secrets-scan / gitleaks`** :
   - 9 détections lors du run CI (commits de 2023 et 2026-03 sur `webApp/vendor/firebase/php-jwt/README.md` et un commit 2023).
   - Revérifié localement (2026-12-21, `gitleaks detect`) : **11 détections** sur l'historique courant (7 `private-key` dans `webApp/vendor/firebase/php-jwt/README.md` de 2026-03 à 2026-04, 1 `private-key` du 2023-06-12 `e012ae30`, et 3 `generic-api-key` dans des tests : `backend/tests/conftest.py` `67ef647d`, `front_DashPlotly/tests/test_token_cookie_auth.py` `e28b1aef`, `app/api/tests/test_postgres_compat.py` `3bfddc06`). Aucune config `.gitleaks.toml` à la racine.
4. **`security / audit`** (`OSV-Scanner (Cargo)`) :
   - `app/importers/Cargo.lock` : `RUSTSEC-2026-0543` (`chrono 0.4.46`) et `RUSTSEC-2026-0555` (`chrono-tz 0.10.4`), tous deux sans version corrective (`FIXED VERSION: --`). Confirmé localement le 2026-12-21 (`osv-scanner 2.7.0`).
5. **`e2e (local)` & `e2e (domain)`** :
   - Flyway passe, puis `learnagement_ade_ical_sync_prod` échouait au montage de `/etc/learnagement/ade_ical_links.json` (`mkdir /etc/learnagement: permission denied` sur le runner GitHub). Correctif `/dev/null` (`42e5f090`) appliqué sur `fix/t92-ci-local` (`deploy/env.skeleton`, `launcher/e2e.py`, `launcher/tests/test_e2e.py`) ; à reconfirmer sur runner GitHub après merge.

## Done when
Une exécution verte de `ci.yml` sur `antoine-tena`.
