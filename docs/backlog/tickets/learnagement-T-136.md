# learnagement#T-136 · Un répertoire des entreprises déjà rencontrées
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `database/migrations/`, `app/api/domains/`, `app/web/views/dashboard/internships/` ; migration oui ; contrat d'API oui
- **Origin**: relecture du schéma, 2026-12-21 : l'entreprise est un texte libre sur chaque stage

« Thales », « THALES » et « Thalès » sont trois entreprises. Impossible de dire à un étudiant où les
anciens sont allés, ni au service des relations entreprises avec qui il travaille le plus.

## Pistes, à choisir ou à remplacer

- [ ] Une table des entreprises, avec le SIRET quand il existe (API ouverte de l'État)
- [ ] Regrouper l'existant : proposer, ne jamais fusionner tout seul
- [ ] Ce que voient les étudiants : entreprise, ville, sujets passés, jamais les noms

## Files

- `app/api/domains/lnm_etudiant/student_internships.py` — edit
- `app/web/views/dashboard/internships/create/view.php` — edit, la saisie assistée

## Done when

La saisie propose les entreprises connues, et trois orthographes fictives deviennent une seule fiche
après validation humaine.
