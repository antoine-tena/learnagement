# learnagement#T-102 · L'affectation de mobilité garde son avancement en base
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t102-t112-mobility-campaign, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/lnm_mobility_assignment/`, `database/migrations/`, `app/web/scripts/mobility-admin/assignment.js` ; migration oui ; contrat d'API oui (réponse du statut)
- **Origin**: `FixMe` de `assignment_routes.py`, croisé avec `API_WORKERS=2`

L'avancement est une variable globale. Avec deux processus, la page interroge parfois celui qui ne
calcule rien et l'affichage saute ; un redémarrage perd tout. Le calcul avance aussi par pauses de
0,5 s, et n'importe quel compte connecté peut lire le statut, message d'erreur compris.

## Pistes, à choisir ou à remplacer

- [ ] Une ligne par lancement : qui, quand, paramètres, étape, résultat, erreur
- [ ] Empêcher deux lancements en même temps, par un verrou en base
- [ ] Réserver le statut aux relations internationales
- [ ] Retirer les pauses : l'avancement montre le vrai travail

## Files

- `app/api/domains/lnm_mobility_assignment/assignment_routes.py` — edit
- `app/api/access_control/route_rules_domains.py` — edit, le droit de lecture du statut
- `app/api/tests/test_mobility_algorithm.py` — test

## Done when

Deux processus rendent le même avancement ; un second lancement simultané reçoit 409 ; un étudiant
reçoit 403 sur le statut.
