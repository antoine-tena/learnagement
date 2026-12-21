# learnagement#T-109 · Une note peut être décimale
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t109-t200-grades-quotas, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `database/migrations-postgres/`, `app/api/domains/lnm_evaluation/`, `launcher/fake_data/` ; migration oui ; contrat d'API oui (type de `evaluation`)
- **Origin**: relecture du schéma, 2026-12-21

`ETU_classical_evaluation.evaluation` est un entier : un 12,5 ne peut pas être enregistré. La clé
unique contient aussi la note elle-même, donc corriger une note crée une ligne au lieu de la
remplacer.

## Pistes, à choisir ou à remplacer

- [ ] `DECIMAL(4,2)`, jamais un nombre flottant
- [ ] Quelle est la vraie clé d'une évaluation : étudiant, module, type et date ?
- [ ] Absent, dispensé, défaillant : une valeur à part plutôt qu'un zéro

## Files

- `database/migrations/` — edit, une migration de schéma seule
- `app/api/domains/lnm_evaluation/evaluations.py` — edit
- `launcher/fake_data/activities.py` — edit, `evaluations`

## Done when

12,5 enregistré puis relu à 12,5 ; moyenne de 12,5 et 13 égale à 12,75 ; les notes existantes
inchangées après migration.
