# learnagement#T-154 · PHP et Dash se ressemblent
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/theme/`, `app/dashboards/assets/` ; migration non ; contrat d'API non
- **Origin**: mail du 2026-12-08, point 2 (« l'interface est éclatée »)

Passer du web aux tableaux de bord donne l'impression de changer de site : autre menu, autres
couleurs, autres boutons.

## Pistes, à choisir ou à remplacer

- [ ] Une seule source pour les couleurs, espacements et polices, lue par le CSS et par Plotly
- [ ] Un menu commun, sans attendre la porte d'entrée (learnagement#T-41)
- [ ] Attendre la réponse de Flavien sur le front (learnagement#T-98) avant tout gros travail

## Files

- `app/web/theme/theme/` — source of truth proposée
- `app/dashboards/main_app/` — edit

## Done when

Deux captures côte à côte, une de chaque application, passent pour le même produit.
