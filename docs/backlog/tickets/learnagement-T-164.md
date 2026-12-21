# learnagement#T-164 · Suivre une requête du navigateur à la base
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/utils/apiProxy.php`, `app/api/core/logging.py`, `app/dashboards/app_tools.py` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21

Une erreur vue par un utilisateur traverse le PHP puis l'API, et rien ne relie les deux journaux.

## Pistes, à choisir ou à remplacer

- [ ] Un numéro créé à l'entrée, transmis partout, écrit dans chaque ligne et montré à l'utilisateur
      en cas de panne
- [ ] Le standard d'OpenTelemetry, déjà en option dans l'API, fait peut-être tout le travail

## Files

- `app/api/core/telemetry.py` — source of truth
- `app/web/utils/apiProxy.php` — edit

## Done when

Le numéro affiché sur une page en erreur retrouve les lignes du PHP et de l'API.
