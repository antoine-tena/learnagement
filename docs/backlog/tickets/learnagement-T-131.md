# learnagement#T-131 · Saisir les notes d'un module
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/domains/lnm_evaluation/`, `app/dashboards/pages/grades/` ou `app/web/`, `database/migrations/` ; migration à décider ; contrat d'API oui
- **Origin**: relecture des routes, 2026-12-21 : les évaluations sont en lecture seule

Les notes s'affichent mais rien ne permet de les entrer. Elles viennent donc forcément d'ailleurs.

## Pistes, à choisir ou à remplacer

- [ ] La question d'abord : Learnagement doit-il être la source des notes, ou les lire dans l'outil
      de scolarité ?
- [ ] Si oui : saisie en tableau, collage depuis un tableur, brouillon puis publication
- [ ] Une note publiée puis changée garde sa trace, avec learnagement#T-147
- [ ] Après learnagement#T-109 et learnagement#T-124

## Files

- `app/api/domains/lnm_evaluation/` — edit
- `app/dashboards/pages/grades/teacher.py` — edit

## Done when

La décision est écrite avec Flavien ; si la saisie est retenue, 30 notes collées depuis un tableur
sont vérifiées puis publiées.
