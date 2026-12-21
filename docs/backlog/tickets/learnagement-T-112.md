# learnagement#T-112 · Les vœux de mobilité se ferment vraiment à la fin de la phase 1
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t102-t112-mobility-campaign, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/lnm_university/`, `app/web/scripts/mobility-map/` ; migration à décider ; contrat d'API non
- **Origin**: `docs/mobility/roadmap.md`, point 1

La feuille de route du module signale qu'un étudiant dont la page est restée ouverte peut encore
modifier ses vœux après la clôture. Le classement serait alors calculé sur des vœux mouvants.

## Pistes, à choisir ou à remplacer

- [ ] Reproduire d'abord : clôturer, puis appeler les routes d'ajout, de déplacement et de
      suppression
- [ ] Une vraie phase de campagne en base (ouverte, close, affectation, réponses), vérifiée par
      chaque route
- [ ] Rouvrir pour un seul étudiant, avec une trace ?

## Files

- `app/api/domains/lnm_university/wishes_manage.py` — edit
- `app/api/domains/lnm_university/wishes_submission.py` — edit
- `app/api/domains/lnm_university/campaign.py` — source of truth de la campagne

## Done when

Après la clôture, toute modification d'un vœu par un étudiant reçoit 409 et la page l'explique.
