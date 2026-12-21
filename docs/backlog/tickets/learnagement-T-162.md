# learnagement#T-162 · Une seule forme pour les erreurs de l'API
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/`, `app/web/utils/apiProxy.php`, `app/dashboards/app_tools.py` ; migration non ; contrat d'API oui (forme des erreurs)
- **Origin**: relecture du code, 2026-12-21 : aucun gestionnaire d'erreurs commun

Une erreur est tantôt une phrase, tantôt une liste, tantôt du texte de la base. Le PHP et Dash
devinent.

## Pistes, à choisir ou à remplacer

- [ ] Un code stable pour la machine, une phrase française pour la personne ; le format standard «
      problem details » convient-il ?
- [ ] Une contrainte de la base devient une phrase claire, jamais un message SQL
- [ ] Changement visible : à annoncer dans le README, ou à introduire à côté de l'ancien ?

## Files

- `app/api/app.py` — edit

## Done when

Les cas 400, 401, 403, 404, 409, 422, 429 et 500 ont la même forme, vérifiée par un test, et aucun
ne contient de SQL.
