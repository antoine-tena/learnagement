# learnagement#T-120 · Des vérifications automatiques sur le `dev` de Flavien
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: dépôt de Flavien, `dev` (`.github/`) ; migration non ; contrat d'API non
- **Origin**: relecture de `upstream/dev`, 2026-12-21 : aucun fichier dans `.github/`

30 à 60 petites PR vont arriver, relues par une seule personne et sans aucune vérification. Sa
branche `feature/visu_stage` contient déjà une faute de frappe bloquante et un numéro de migration
en double, que la machine aurait vus.

## Pistes, à choisir ou à remplacer

- [ ] Commencer petit : ruff, tests de l'API, un numéro par migration
- [ ] Le commentaire de rapport du fork, une fois la confiance installée
- [ ] À placer dans learnagement#T-89 juste après les PR de structure, et non au lot 22
- [ ] Combien de minutes GitHub Actions le compte de Flavien a-t-il ?

## Files

- `.github/workflows/ci.yml` — source of truth des tâches
- `launcher/tests/test_migrations.py` — source of truth du contrôle des numéros

## Done when

Une PR d'essai avec un numéro de migration en double est signalée en moins de cinq minutes sur le
dépôt de Flavien.
