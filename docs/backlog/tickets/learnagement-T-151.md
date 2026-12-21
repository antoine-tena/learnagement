# learnagement#T-151 · Simuler l'affectation avant de la publier
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/lnm_mobility_assignment/`, `app/web/scripts/mobility-admin/` ; migration à décider ; contrat d'API oui
- **Origin**: idée, 2026-12-21

Lancer l'affectation l'enregistre aussitôt. On ne peut pas essayer « deux places de plus au Québec »
sans toucher au vrai résultat.

## Pistes, à choisir ou à remplacer

- [ ] Simuler, comparer deux réglages, puis publier celui qu'on garde
- [ ] Garder les années passées pour comparer
- [ ] Partir de `MOB_assignment_run`, qui garde chaque lancement (learnagement#T-102, faite)

## Files

- `app/api/domains/lnm_mobility_assignment/assignment_routes.py` — edit
- `app/web/scripts/mobility-admin/assignment.js` — edit

## Done when

Une simulation ne change aucune ligne de `MOB_assignment`, et la publier donne exactement le
résultat simulé.
