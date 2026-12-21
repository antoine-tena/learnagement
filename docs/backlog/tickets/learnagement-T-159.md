# learnagement#T-159 · Les listes longues arrivent par pages
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/`, `app/web/`, `app/dashboards/` ; migration non ; contrat d'API oui
- **Origin**: mesure de `openapi.json`, 2026-12-21 : aucun paramètre de page

Chaque liste est renvoyée entière. L'annuaire charge tous les étudiants pour en montrer
quelques-uns, puis pagine dans le navigateur.

## Pistes, à choisir ou à remplacer

- [ ] Mesurer d'abord avec le jeu `large` : quelles routes dépassent 1 Mo ou une seconde ?
- [ ] Recherche et tri côté API, sinon la pagination casse la recherche
- [ ] Sans paramètre, garder l'ancien comportement avec un plafond ?

## Files

- `app/web/scripts/liste_personnel.js` — edit
- `app/api/domains/lnm_etudiant/students_list.py` — edit

## Done when

L'annuaire du jeu `large` s'ouvre avec moins de 100 Ko de données, et la recherche trouve toujours
tout le monde.
