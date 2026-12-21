# learnagement#T-124 · Des coefficients pour les évaluations et les modules
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress — branch feat/t124-t207-grade-weights, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `app/api/domains/lnm_evaluation/`, `app/importers/` ; migration oui ; contrat d'API oui
- **Origin**: https://github.com/FlavienVernier/learnagement/issues/5

Aucun coefficient n'existe dans la base. La moyenne d'un module est la moyenne simple de ses notes,
ce qui est faux dès qu'un examen compte double.

## Pistes, à choisir ou à remplacer

- [ ] D'où viennent les coefficients : le MCCC, le catalogue de l'université, la saisie ?
- [ ] Coefficient de l'évaluation dans le module, et du module dans l'UE
- [ ] Tant que le coefficient manque, afficher « moyenne non pondérée » plutôt qu'un chiffre
      trompeur

## Files

- `app/api/domains/lnm_evaluation/evaluations.py` — edit, la moyenne
- `app/importers/scripts/scrape_maquette.py` — source possible des valeurs

## Done when

Notes 10 (coefficient 1) et 16 (coefficient 2) donnent 14 ; sans coefficient, l'écran le dit.
