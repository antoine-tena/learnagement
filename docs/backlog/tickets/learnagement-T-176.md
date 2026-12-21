# learnagement#T-176 · Voir dans la PR ce qui change à l'écran
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `tests/e2e/`, `.github/` ; migration non ; contrat d'API non
- **Origin**: `docs/architecture.md`, « Les relectures » : captures annoncées, pas encore faites

Le relecteur d'une page doit la lancer pour la voir. Le parcours de toutes les pages existe : il ne
lui manque que les captures et la comparaison.

## Pistes, à choisir ou à remplacer

- [ ] Avant et après, seulement pour les pages qui changent
- [ ] Dates et hasard figés, sinon tout change à chaque fois
- [ ] Où garder les images ? Le jeu est fictif, elles peuvent être publiques

## Files

- `tests/e2e/walkthrough.py` — edit
- `.github/scripts/pr-report.sh` — edit

## Done when

Une PR qui change la couleur d'un bouton montre les deux images ; une PR sans effet visible n'en
montre aucune.
