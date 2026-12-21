# learnagement#T-204 · Post-release · vérifier les quotas de mobilité de l'année
- **Type**: task
- **Priority**: 🟠 important
- **Status**: blocked — waiting for Flavien (la release qui porte learnagement#T-200)
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: aucune app ; migration non ; contrat d'API non ; production seulement
- **Origin**: learnagement#T-200

Avant learnagement#T-200, la page enregistrait les quotas sous `2025-2026`, quelle que soit l'année.
Après la mise à jour, elle lit ceux de l'année en cours : elle peut donc les afficher vides.

- [ ] Demander aux relations internationales de vérifier les quotas affichés et de les ressaisir
- [ ] Leur faire confirmer que l'année des quotas est celle de la campagne, pas celle du départ
- [ ] Ne lancer l'affectation qu'après

## Files
- `app/web/scripts/mobility-admin/quotas.js` : source of truth de l'année affichée

## Done when
Les quotas affichés en production sont ceux que les relations internationales ont confirmés.
