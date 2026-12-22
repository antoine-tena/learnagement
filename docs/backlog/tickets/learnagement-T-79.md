# learnagement#T-79 · Un parcours de toutes les pages sur une instance lancée
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — `uv run python Learnagement.py e2e --mode local`, puis `--mode domain`, en entier sur une machine libre ; défauts trouvés jusqu'ici corrigés et testés un par un, aucun passage complet constaté après
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `tests/` (nouveau dossier de bout en bout), `launcher/` (commande), `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: essai du 2026-12-10 ; learnagement#T-34, learnagement#T-32

Le 2026-12-10, un parcours à la main a trouvé en quelques minutes une page cassée pour tous après
une visite anonyme, des routes en 500 et dix pages de Dash en erreur, que les tests ne voyaient
pas. Il doit pouvoir se relancer.

- [x] Une instance jetable avec le jeu fictif, sans clavier ni Let's Encrypt : prévoir dans le
      lanceur les réponses qui manquent hors terminal (questions de la base) et des ports hauts
      pour Traefik (podman sans droits ne publie pas 80 ni 443)
- [x] Playwright : pour chaque compte de démonstration, connexion, chaque entrée des menus du web
      et de Dash, déconnexion ; d'abord un visiteur anonyme
- [x] Échec si : réponse 500, erreur dans la console, jeton dans une URL, page « No Token » pour un
      utilisateur connecté
- [x] Modes `local` et `domain` ; passkeys et CAS hors champ
- [x] En CI à la release seulement (trop long pour chaque commit, [FAST-CI])
- [ ] Vérification sur une instance complète (`uv run python Learnagement.py e2e --mode local` et `--mode domain`)

## Vérification locale (2026-12-11)
- `tests/e2e/test_guards.py` : 2 passed
- `launcher/tests/test_e2e.py` : 4 passed (dans les 192 tests de `launcher/tests/`)
- Reste à vérifier : exécution sur une instance complète (`uv run python Learnagement.py e2e --mode local` et `--mode domain`).

## Vérification E2E locale v2 (2026-12-21, `fix/t79-e2e-local-verify-v2`)
- Correctifs appliqués et vérifiés :
  - `V0.3.8__data_Polytech_Annecy_Chambery.sql` (`MOB_filiere_quotas` → `MOB_filiere_quota`, `MOB_wishes` → `MOB_wish`) et `deploy/compose/flyway.yml` (`healthcheck: ["CMD", "true"]`) ; les 19 migrations Flyway (`v0.5.2`), `V0.3.8` et `V0.99.9__fake_data.sql` passent en E2E.
  - Préfixes de registre explicites (`docker.io/` / `docker.io/library/`) ajoutés sur les 15 lignes `image:` courtes de `deploy/compose/*.yml` (test de régression dans `launcher/tests/test_e2e.py`).
  - Cause `learnagement_ade_ical_sync_prod` unhealthy : `deploy/env.prod` pose `ADE_ICAL_SYNC=true` alors que `launcher/e2e.py` ne surchargeait que `ADE_ICAL_LINKS_FILE=/dev/null` (`is_file()` faux sur `/dev/null` → `last_error`). Corrigé avec `ADE_ICAL_SYNC=false` dans `E2E_OVERRIDES`.
  - Cause `socket_proxy_tecnativa_prod` unhealthy : `podman.socket` arrêté et `/run/user/1000/podman/podman.sock` transformé en dossier vide par un montage précédent (`podman info` renvoyait `true` → HAProxy 503 `SC--`). Vérification `stat.S_ISSOCK` ajoutée dans `launcher/docker.py:_podman_socket()` ; après suppression du dossier vide et démarrage de `podman.socket`, `/_ping` renvoie `200 OK`.
  - Collisions/régressions Traefik corrigées pendant l'essai : `FRONT_PHP_PORT` et `INSTANCE_PORT` passés de `18443` à `18444` dans `launcher/e2e.py` (collision avec `TRAEFIK_HTTPS_PORT=18443` → `rootlessport conflict with ID 4`), et `--entrypoints.ep_front_php.address=:${FRONT_PHP_PORT} # si: local` restauré dans `deploy/compose/traefik.yml` (perdu lors du merge `26efe279`).
- Blocage d'alors avant Playwright, levé depuis par la suppression de `glitchtip_worker` (learnagement#T-70) :
  - `learnagement_glitchtip_worker_prod` échoue au démarrage : `crun: executable file '/code/./bin/run-celery-with-beat.sh' not found`. Dans `docker.io/glitchtip/glitchtip:7.0.1`, `/code/bin/run-worker.sh` s'arrête explicitement en code 1 (`A dedicated worker is no longer supported. GlitchTip runs one process that serves HTTP and consumes the task queue: run ./bin/start.sh as a single deployment and remove this one.`). À corriger dans un ticket dédié : supprimer `glitchtip_worker` (`launcher/config.py`, `deploy/compose/glitchtip_worker.yml`, `deploy/env.manifest.toml`, `README.md`, `docs/prod.md`, `launcher/tests/test_compose_env.py`) et aligner `deploy/compose/glitchtip.yml` sur `./bin/start.sh` et `VALKEY_URL`.
