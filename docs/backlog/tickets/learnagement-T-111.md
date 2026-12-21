# learnagement#T-111 · Deux étudiants peuvent faire le même stage
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: in progress — branch feat/t111-t115-internships-map, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `database/migrations/`, `app/api/domains/lnm_etudiant/`, `launcher/fake_data/` ; migration oui ; contrat d'API non
- **Origin**: relecture du schéma, 2026-12-21

`LNM_stage` est unique sur (`entreprise`, `intitule`). Deux « Développeur web » dans la même
entreprise, la même année ou trois ans plus tard, sont donc refusés. L'intitulé est aussi limité à
50 caractères.

## Pistes, à choisir ou à remplacer

- [ ] Quelle clé : étudiant et date de début ?
- [ ] Quel message affiche la page aujourd'hui quand la base refuse ?

## Files

- `database/migrations/` — edit
- `app/web/views/dashboard/internships/create/actions.php` — edit, le message

## Done when

Deux étudiants enregistrent le même intitulé dans la même entreprise ; le même stage saisi deux fois
pour le même étudiant est refusé avec un message clair.
