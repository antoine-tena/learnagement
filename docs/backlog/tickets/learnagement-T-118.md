# learnagement#T-118 · Comprendre MRDBF et l'écrire
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: to verify — relecture de `docs/mrdbf.md` par Flavien
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `docs/` ; migration non ; contrat d'API non
- **Origin**: mail de Flavien du 2026-12-09 (« trop long à expliquer l'idée ici, mais on pourra en discuter »)

MRDBF construit une partie de l'interface à partir de la structure de la base. learnagement#T-84
(droits), learnagement#T-91 (renommage des tables) et la suite de Postgres en dépendent, et seul
Flavien le connaît.

## Pistes, à choisir ou à remplacer

- [x] Lire d'abord `MRDBF_system_request` et les tables `VIEW_*`, et écrire ce qu'on en comprend
- [x] Préparer cinq questions, pour une seule conversation : à la fin de `docs/mrdbf.md`
- [ ] Lui poser les cinq questions, puis corriger la page
- [ ] Est-ce encore utilisé en production, ou est-ce une idée à reprendre ?

## Files

- `docs/mrdbf.md` — edit
- `database/migrations/V0.0.0__schema_init.sql` — source of truth des tables
- `docs/glossary.md` — edit

## Done when

Une page de `docs/` relue par Flavien explique l'idée, ce qui s'en sert, et ce qu'un renommage
casserait.
