# learnagement#T-140 · Le service des enseignants en heures équivalent TD
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/lnm_enseignant.py`, `app/dashboards/pages/teaching_load/` ; migration à décider ; contrat d'API oui
- **Origin**: relecture du code, 2026-12-21 : aucune pondération CM, TD, TP trouvée

La base compare un service de 192 h à des heures de cours, mais aucune conversion en équivalent TD
n'apparaît dans le code. Une heure de CM ne compte pas comme une heure de TD dans le service
officiel : le total affiché pourrait être faux.

## Pistes, à choisir ou à remplacer

- [ ] Vérifier d'abord ce que montre l'écran pour un enseignant fictif calculé à la main
- [ ] Les coefficients exacts, et le cas des heures complémentaires, sont à confirmer par le service
      du personnel
- [ ] Décharges, encadrement de stages et de projets : comptés comment à l'USMB ?
- [ ] Les coefficients en configuration datée : ils changent

## Files

- `app/api/domains/lnm_enseignant.py` — edit, les routes de charge
- `app/dashboards/pages/teaching_load/teacher.py` — edit

## Done when

Trois cas validés par le service du personnel donnent le même total que lui, au quart d'heure près.
