# learnagement#T-144 · Garder les maquettes des années passées
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `docs/adr/`, `database/migrations/`, `app/api/domains/maquette_module/` ; migration oui ; contrat d'API oui
- **Origin**: relecture du schéma, 2026-12-21

`MAQUETTE_module` est unique par code, sans année. Changer les heures d'un module réécrit donc le
passé : le bilan de l'an dernier devient faux.

## Pistes, à choisir ou à remplacer

- [ ] Une version par année, ou des dates de validité ?
- [ ] Que deviennent les notes et les séances rattachées au module ?
- [ ] Commencer par une décision écrite et un essai sur une copie
- [ ] Avec learnagement#T-123 et learnagement#T-122 : les mêmes tables, une seule migration

## Files

- `database/migrations/V0.0.0__schema_init.sql` — source of truth
- `docs/adr/` — edit

## Done when

La décision est acceptée ; sur une copie, changer un module en 2027 laisse le bilan 2026 identique.
