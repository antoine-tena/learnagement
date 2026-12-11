# learnagement#T-70 · Suivi de production : routes lentes, plantages, alertes par mail
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — branch feat/t70-production-monitoring, since 2026-12-10
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `deploy/compose/` (nouveau fragment), `deploy/env.*`, `launcher/config.py`, `app/api/app.py`, `app/dashboards/main.py`, `app/web/` (init), `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09, « GROS OUI » à la question e) ; point 3.5 (canal d'alerte ouvert : mail, Slack, Signal…)

Aujourd'hui, seuls les logs disent ce qui se passe. Flavien veut savoir quelle page est lente,
quelle route plante, et être prévenu avant que les utilisateurs ne s'en plaignent.

Décidé (plein pouvoir) : **GlitchTip**, auto-hébergé sur le serveur de l'instance. Il reçoit les
erreurs et les durées par le SDK Sentry (Python, PHP, JavaScript), fait des sondes de
disponibilité et des « heartbeats », et alerte par mail ou par webhook (Slack, Mattermost…).
Auto-hébergé parce que les erreurs peuvent porter des données personnelles : rien ne part chez un
tiers. Canal par défaut : le **mail** (le SMTP de l'université), un webhook en option.

- [ ] Vérifier d'abord, sur une instance jetable, ce que la version courante de GlitchTip demande
      (Postgres, Valkey/Redis, mémoire) et fait (sondes, heartbeat, alertes mail et webhook) ;
      noter les chiffres dans le bilan. S'il manque les sondes : Uptime Kuma à côté, pour elles seules
- [x] Fragment compose dans `prod` (et un environnement `monitoring` pour l'essayer en dev),
      image par digest, utilisateur non root, sonde ; derrière Traefik sur `<domaine>/suivi` ou
      seulement en local, comme phpMyAdmin (`127.0.0.1`)
- [x] SDK dans l'API (FastAPI), Dash et le PHP : DSN par le `.env` (`MONITORING_DSN`, vide =
      éteint), `send_default_pii=False`, un `before_send` qui retire mails, logins, jetons,
      cookies, corps de requête ; `user_id` seulement ([PERSONAL-DATA])
- [x] Durées : traces sur une part des requêtes (`MONITORING_TRACES_RATE`, 0.1 par défaut), le nom
      de la route en gabarit (`/etudiants/{id_etudiant}`), jamais l'URL réelle
- [x] Sondes : accueil du web, `/api/health` (à créer si absente), Dash ; heartbeat de la
      sauvegarde : `BACKUP_ALERT_URL` pointe sur lui (learnagement#T-44)
- [x] Alertes : route en erreur 5xx, p95 d'une route au-dessus de `MONITORING_SLOW_MS` (2000 par
      défaut), sonde en échec 2 fois de suite, heartbeat manqué ; destinataires
      `MONITORING_ALERT_EMAILS`
- [x] `docs/prod.md` : où lire le suivi, qui reçoit quoi, comment ajouter un webhook ; README

## Tests attendus
| Cas | Attendu |
|---|---|
| Exception levée dans une route de l'API | un événement, route en gabarit, aucun mail ni login dedans |
| Erreur dont le message contient `alice@example.org` | le mail est remplacé avant l'envoi |
| `MONITORING_DSN` vide | aucun envoi, l'application démarre comme avant |
| Sauvegarde ratée | heartbeat manqué, un mail dans la boîte de test (Mailpit jetable) |

## Vérification locale (2026-12-11)
- `app/api/tests/test_monitoring.py` : 3 passed
- `app/dashboards/tests/test_monitoring.py` : 3 passed (dans les 128 tests de `app/dashboards/tests/`)
- `app/web/tests/monitoring.test.mjs` : 4 passed (dans les 30 tests de `app/web`)
- Reste à vérifier : essai sur une instance jetable avec GlitchTip et Mailpit (ressources, sondes, heartbeat, alertes mail/webhook).
