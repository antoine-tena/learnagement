# learnagement#T-135 · Les avis des étudiants partis en mobilité
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/domains/lnm_university/`, `app/web/scripts/mobility-map/`, `database/migrations/` ; migration oui ; contrat d'API oui
- **Origin**: relecture du schéma, 2026-12-21

`LNM_universite` a cinq notes (académique, vie sociale, logement, démarches, expérience globale) et
un nombre d'avis, qu'aucun code ne lit ni n'écrit. L'idée a été prévue puis oubliée.

## Pistes, à choisir ou à remplacer

- [ ] Une ligne par avis, et la moyenne calculée, au lieu de moyennes stockées
- [ ] Un avis libre se modère ; avec peu d'avis, son auteur se devine
- [ ] Demander l'avis au retour, avec learnagement#T-130
- [ ] En attendant la fusion des deux tables d'universités, prévue par Flavien

## Files

- `app/web/scripts/mobility-map/` — edit
- `database/migrations/V0.0.0__schema_init.sql` — source of truth des colonnes

## Done when

Un étudiant revenu donne un seul avis ; la carte montre la moyenne et le nombre d'avis à partir d'un
minimum choisi.
