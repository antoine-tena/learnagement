# learnagement#T-95 · Plus aucun jeton dans les liens
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-12
- **Effort**: S · **Owner**: — · **Due**: — · **Session**: claude sonnet medium, fix/t95-token-links
- **Touches**: `app/web/` (vues des tableaux de bord, `utils/auth.php`), `app/dashboards/` (`main.py`, barre latérale), `lab/javascript/nextjs/` ; migration non ; contrat d'API non
- **Origin**: synchro learnagement#T-93 ; `upstream/dev` passe encore `?jwt_token=` (`front_PHP/views/dashboard/python.php:15`, `nextjs.php:16`) et `?token…` dans les liens de la barre latérale de Dash (`front_DashPlotly/main.py:158`)

Un jeton dans une URL fuit : historique du navigateur, journaux d'Apache et de Traefik, en-tête
`Referer`, copier-coller d'un lien. Le fork lit déjà le jeton de Dash dans le cookie `lnm_token`
(`app/web/utils/auth.php`), mais la reprise de `upstream/dev` peut en ramener, et la barre
latérale de Dash recopiait l'argument dans chaque lien.

- [ ] Après learnagement#T-93 : relever chaque lien, redirection ou `iframe` qui porte un jeton
      (`jwt_token`, `token`, `Authorization` en paramètre), dans le PHP, Dash et Next.js
- [ ] Dash et Next.js lisent le jeton du cookie `HttpOnly`, `Secure`, `SameSite=Strict` ;
      les liens de la barre latérale n'en portent plus
- [ ] Un jeton encore reçu en paramètre (ancien favori) : refusé ou retiré de l'URL par une
      redirection, jamais journalisé ([PERSONAL-DATA])
- [ ] Les journaux masquent déjà `?token=` (`test_monitoring.py`, `test_telemetry.py`) : le
      vérifier pour `jwt_token`
- [ ] Le changement est proposé à Flavien dans la file de learnagement#T-89

## Tests attendus
| Cas | Attendu |
|---|---|
| `grep -rnE "[?&](jwt_)?token=" app/web app/dashboards lab --include=*.php --include=*.py --include=*.ts*` hors tests | rien |
| Ouverture d'un tableau de bord Dash après connexion | page servie, aucun jeton dans l'URL ni dans les liens de la barre |
| Requête `/dash/...?jwt_token=abc` | jeton ignoré ou URL nettoyée ; le journal montre `jwt_token=***` |
| Cookie absent ou expiré | renvoi vers la connexion, pas d'erreur 500 |
