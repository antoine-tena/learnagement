# learnagement#T-163 · Des tableaux de bord qui s'ouvrent en moins de deux secondes
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/`, `app/api/domains/` ; migration non ; contrat d'API à décider
- **Origin**: relecture du code, 2026-12-21 : environ 75 appels à l'API écrits dans Dash

Chaque page fait ses appels les uns après les autres, et plusieurs redemandent la même donnée.
Personne n'a mesuré ce que cela coûte.

## Pistes, à choisir ou à remplacer

- [ ] Mesurer d'abord : appels et temps par page, sur le jeu `large`
- [ ] Regrouper, lancer ensemble, ou une route faite pour la page
- [ ] Un cache par utilisateur et par page, jamais entre utilisateurs

## Files

- `app/dashboards/app_tools.py` — edit

## Done when

Le relevé avant et après est dans la PR, et les cinq pages les plus lentes passent sous deux
secondes.
