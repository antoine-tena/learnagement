# learnagement#T-121 · Chaque PR dit qui gagne ou perd un accès
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `.github/scripts/`, `app/api/access_control/` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-84 (droits exportables) croisé avec le rapport de PR

Les droits s'exportent en données. Comparer l'export avant et après une PR donnerait la phrase que
le relecteur cherche : « les étudiants pourront lire `GET /…` ».

## Pistes, à choisir ou à remplacer

- [ ] Un ajout d'accès sur une donnée personnelle demande-t-il une approbation de plus ?
- [ ] Une phrase par profil, plutôt qu'un diff de JSON

## Files

- `.github/scripts/pr-report.sh` — edit
- `app/api/access_control/rules.py` — source of truth des droits

## Done when

Une PR d'essai qui ouvre une route aux étudiants l'affiche en clair dans son commentaire ; sans
changement de droits, rien ne s'ajoute.
