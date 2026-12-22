# learnagement#T-210 · La vue enseignant des notes ne mélange plus les homonymes
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: in progress — branch fix/t161-t210-dash-token-homonyms, since 2026-12-22
- **Opened**: 2026-12-22
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/dashboards/pages/grades/` ; migration non ; contrat d'API non
- **Origin**: vu en faisant learnagement#T-205

Deux étudiants de même nom sont fusionnés dans la vue enseignant des notes, et « Podium : »
s'affiche vide.

- [x] Reproduire avec deux homonymes fictifs, puis regrouper par numéro d'étudiant
- [x] Le podium montre les trois premiers rangs, ou disparaît s'il n'a rien à montrer

Décidé le 2026-12-22 : la route `/evaluations/classical/enseignants/{id}` rend aussi
`id_etudiant` (colonne ajoutée, contrat OpenAPI inchangé). Les ex æquo partagent leur rang et sont
tous nommés ; « (n° …) » ne suit un nom que s'il est porté deux fois dans la promo affichée. Sans
aucune note, la vue dit « Aucune donnée », sans podium.

À savoir : `LNM_etudiant` impose aujourd'hui `UNIQUE (nom, prenom)` ; deux étudiants de même nom ne
peuvent pas être saisis, seule la concaténation peut encore les confondre (« Le Roy » + « Jean » et
« Le » + « Roy Jean »).

## Files
- `app/dashboards/pages/grades/teacher.py` : edit

## Done when
Deux homonymes gardent chacun leurs notes, et le podium n'est jamais vide.
