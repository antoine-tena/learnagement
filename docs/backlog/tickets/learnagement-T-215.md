# learnagement#T-215 · Le certificat interne prévient avant d'expirer
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `launcher/security.py`, `launcher/cli.py`, `launcher/doctor/`, `launcher/rotation/plan.py`, `docs/runbook.md` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-186 et learnagement#T-185, 2026-12-22

Le certificat interne dure 365 jours et personne n'est prévenu de sa fin. Ce jour-là, le site
s'ouvre mais plus rien ne joint l'API : ni connexion, ni données.

Relu le 2026-12-22 ; la panne elle-même n'a pas été rejouée :

- `generate_internal_cert` (`launcher/security.py`) pose 365 jours. Seuls `python -m
  launcher.security`, à la main, et le mode E2E l'appellent.
- `start` ne refait que le certificat de Traefik en mode `local` (`launcher/local_cert.py`, moins de
  30 jours restants) ; `doctor` ne regarde aucun certificat.
- Le PHP (`apiProxy.php`, `CURLOPT_SSL_VERIFYPEER`) et Dash (`app_tools.py`, `verify=`) vérifient ce
  certificat : expiré, il est refusé.
- `rotate-secrets` dit de supprimer `deploy/certs/`, que « le lanceur refait » (`rotation/plan.py`) :
  faux pour l'interne et l'externe, l'instance ne repartirait pas.

Le certificat externe dure un an lui aussi, mais Traefik ne le vérifie pas (`transports.yml`).

- [ ] Reproduire : un certificat interne déjà expiré, l'appel du PHP ou de Dash à l'API échoue
- [ ] `start` refait le certificat interne absent ou à moins de 30 jours de sa fin, avant de lancer
      les conteneurs, comme il le fait pour celui de Traefik
- [ ] `doctor` dit la date de fin : attention sous 30 jours, bloquant une fois expiré, avec la
      commande. Il n'utilise que la bibliothèque standard
- [ ] Une instance qui tourne un an sans redémarrer est prévenue aussi : l'alerte des sauvegardes
      (`BACKUP_ALERT_URL`) existe déjà, à réutiliser si elle convient
- [ ] `rotation/plan.py` et `docs/runbook.md` disent vrai

## Tests attendus
| Fin du certificat | `doctor` | `start` |
|---|---|---|
| dans 31 jours | ok, date affichée | gardé tel quel |
| dans 29 jours | attention, avec la commande | refait, valable 365 jours |
| hier | bloquant | refait |
| fichier absent | bloquant | créé |

## Files

- `launcher/security.py`, `launcher/cli.py`, `launcher/doctor/report.py` — edit
- `launcher/local_cert.py` (`cert_is_up_to_date`) — l'exemple à suivre

## Done when

Un certificat interne à 29 jours de sa fin est signalé par `doctor` et refait par `start`, et la
connexion marche ensuite.
