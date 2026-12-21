# learnagement#T-150 · Les chiffres du catalogue de mobilité
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/scripts/mobility-admin/`, `app/api/domains/lnm_university/` ; migration non ; contrat d'API oui
- **Origin**: `docs/mobility/roadmap.md`, point 3

Le tableau de bord des relations internationales ne compte pas les universités, ni celles qui
ouvrent des places au S8, au S9 ou aux deux, ni la part d'étudiants servis.

## Pistes, à choisir ou à remplacer

- [ ] Calculés par l'API, pas dans le navigateur
- [ ] La part servie par rang de vœu en dit plus que la part totale

## Files

- `app/web/scripts/mobility-admin/kpis.js` — edit
- `docs/mobility/roadmap.md` — edit, retirer le point

## Done when

Les quatre comptes et le taux correspondent à une requête SQL faite à la main sur le jeu fictif.
