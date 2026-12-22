# learnagement#T-141 · Prévu, saisi, réalisé : un seul écran
- **Type**: idea
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/dashboards/pages/curriculum/`, `app/api/domains/maquette_module/` ; migration non ; contrat d'API oui
- **Origin**: README (« la cohérence entre le MCCC, le prévisionnel et la planification réelle »)

C'est la raison d'être de l'outil, et elle est éclatée : deux contrôles dans l'API, une page de
vérification, et la commande `learnagement-scraping matching` (scripts des étudiants).

## Pistes, à choisir ou à remplacer

- [ ] Une ligne par module, trois colonnes, l'écart en évidence ; un clic donne les séances en cause
- [ ] À partir de quel écart faut-il alerter ?
- [ ] Celui qui peut corriger le fait depuis l'écran
- [ ] Dépend de learnagement#T-110

## Files

- `app/dashboards/pages/curriculum/curriculum_data/comparison.py` — edit
- `app/importers/src/learnagement_scraping/matching/` — source of truth du rapprochement

## Done when

Sur le jeu fictif, trois écarts posés exprès sont les trois premières lignes, et chacun mène à sa
cause.
