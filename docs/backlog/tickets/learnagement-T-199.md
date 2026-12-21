# learnagement#T-199 · Post-release · refermer les vœux de mobilité déjà clos
- **Type**: task
- **Priority**: 🟠 important
- **Status**: blocked — waiting for Flavien (la release qui porte learnagement#T-112)
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: aucune app ; migration non ; contrat d'API non ; production seulement
- **Origin**: learnagement#T-112

La migration `V0.5.4` crée la phase de saisie des vœux, ouverte. Avant elle, la clôture n'était pas
gardée en base : si la phase 1 est déjà close en production, la saisie se rouvre à la mise à jour.

- [ ] Demander aux relations internationales si la phase 1 de l'année est close
- [ ] Si oui, la clore de nouveau depuis la page d'administration, juste après la mise à jour

## Files
- `app/api/domains/lnm_university/wish_phase.py` : source of truth de la phase

## Done when
Si la phase 1 était close, `MOB_campaign.wishes_closed_at` est rempli en production et un étudiant
ne peut plus modifier ses vœux.
