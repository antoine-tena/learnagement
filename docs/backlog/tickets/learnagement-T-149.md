# learnagement#T-149 · Une note de santé des données
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/pages/checks_administratif/`, `app/api/system/check/` ; migration non ; contrat d'API oui
- **Origin**: idée, 2026-12-21, à partir des routes de contrôle existantes

Des contrôles existent (modules sans UE, séances sans intervenant, doublons), chacun dans sa route.
Personne ne voit si la base va mieux ou moins bien que le mois dernier.

## Pistes, à choisir ou à remplacer

- [ ] Une ligne par contrôle : nombre, gravité, évolution, responsable, lien pour corriger
- [ ] La courbe demande de garder un relevé par jour
- [ ] Finir le contrôle encore marqué « ToDo to finished »

## Files

- `app/api/system/check/routes.py` — edit
- `app/dashboards/pages/checks_administratif/layout.py` — edit

## Done when

Tous les contrôles sur une page, triés par gravité, et une anomalie fictive corrigée fait baisser
son compteur.
