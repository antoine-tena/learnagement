# learnagement#T-205 · Le rang et l'histogramme des notes sont justes
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch fix/mobility-quota-grades-rank, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/pages/grades/` ; migration non ; contrat d'API non
- **Origin**: vu en faisant learnagement#T-109

Dans le tableau de bord des notes, le rang est inversé et commence à 0 (il compte les notes plus
basses), et l'histogramme trace les notes au lieu de les compter.

- [ ] Reproduire, puis corriger. Tests attendus, pour 16, 12,5, 12,5 et 8 : rangs 1, 2, 2 et 4
- [ ] L'histogramme compte les étudiants par tranche ; la somme des barres vaut l'effectif

## Files
- `app/dashboards/pages/grades/data.py` : edit

## Done when
La meilleure note a le rang 1, les ex æquo le même rang, et l'histogramme montre des effectifs.
