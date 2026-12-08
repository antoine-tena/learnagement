# learnagement#T-67 · Le lien vers Dash et le montage des scripts SQL, après Traefik
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-09
- **Effort**: XS · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet low
- **Touches**: `app/web/views/dashboard/python.php`, `deploy/compose/data_mysql.yml`, `tests/integration/` ; migration non ; contrat d'API non
- **Origin**: bilans de learnagement#T-59 et learnagement#T-63, 2026-12-09

- [ ] `app/web/views/dashboard/python.php` construit l'adresse de Dash avec `SERVER_NAME:FRONT_DASH_PORT` :
      derrière Traefik en mode `domain`, Dash n'est pas sur ce port. Prendre `FRONT_DASH_URL`, que
      le lanceur pose avec son protocole ; test Node ou PHP qui le vérifie
- [ ] `deploy/compose/data_mysql.yml` monte `database/docker-entrypoint-initdb.d` sans `:ro` : ajouter
      `:ro`. Le test `test_sql_staging_mount_is_read_only` de `tests/integration/` passe alors (retirer
      son `xfail` strict)

Le cookie `lnm_token`, qui n'arrive pas à Dash sur un autre sous-domaine, n'est pas dans ce
ticket : il attend la réponse de Flavien (Dash sur `<domaine>/dash` ou sur `dash.<domaine>`).
