# learnagement#T-70 · Suivi de production : routes lentes, plantages, alertes par mail
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — production, sous Traefik avec le vrai domaine (`/suivi`, SDK vers l'adresse publique)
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

- [x] Vérifier d'abord, sur une instance jetable, ce que la version courante de GlitchTip demande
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
- [ ] Alertes : route en erreur 5xx, p95 d'une route au-dessus de `MONITORING_SLOW_MS` (2000 par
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

## Essai sur une instance jetable (2026-12-21, GlitchTip 7.0.1, Mailpit)
- GlitchTip 7 : un seul processus (`bin/start.sh`), PostgreSQL ≥ 14, Valkey facultatif
  (`VALKEY_URL`). Au repos : GlitchTip ~220 Mo, PostgreSQL 60 à 80 Mo, Valkey 7 à 13 Mo. Sain en
  ~40 s sur une base déjà migrée. Sondes *GET*, *TCP Port* et *Heartbeat* présentes : pas besoin
  d'Uptime Kuma.
- Constaté : deux erreurs reçues, un mail « 2 errors reported in api » et un webhook ; sonde en
  500 deux fois (intervalle 15 s) : mail et webhook « is down » ; `backup.sh health` sain : mail
  « is back up » ; sauvegarde ratée (intervalle 30 s, seuil 2) : mail « is down » 80 s plus tard.
- Inscription fermée (403) dès qu'un compte existe ; ouverte avant.
- Corrigé : conteneur worker supprimé, `ENABLE_USER_REGISTRATION` (l'ancien nom était ignoré),
  alias `glitchtip` (Django répondait 400 au nom de conteneur), `BASE_PATH` sous `/suivi`, DSN à
  préfixe en PHP et JavaScript, `BACKUP_HEARTBEAT_URL` à la place de `BACKUP_ALERT_URL` (appelée
  à l'échec, elle aurait dit que tout allait bien).

## Reste
- **p95 au-dessus de `MONITORING_SLOW_MS`** : GlitchTip 7 n'a pas d'alerte sur les durées (erreurs
  et sondes seulement). Décidé le 2026-12-22 : y renoncer, les durées se lisent dans
  *Performance* ; un script à part serait un second système d'alerte à entretenir.
- La sonde de l'API n'appelle pas `/api/health` (API non publiée, certificat auto-signé) : sonde
  *TCP Port*.
- `MONITORING_ALERT_EMAILS`, `MONITORING_WEBHOOK_URL`, `MONITORING_SLOW_MS` ne sont lues par aucun
  code. Décidé le 2026-12-22 : gardées comme repères, dites telles dans `deploy/env.skeleton`.
- Non essayé : sous Traefik avec un vrai domaine (SDK vers l'adresse publique, `/suivi`).
