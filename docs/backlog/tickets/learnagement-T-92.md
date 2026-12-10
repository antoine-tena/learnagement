# learnagement#T-92 · La CI complète tourne une fois sur le fork
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-11
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: mail à Flavien du 2026-12-11 ; au 2026-12-10, `ci.yml` n'avait aucune exécution

La CI complète ne part que d'une branche `release/**` : elle n'a jamais tourné.

- [ ] La lancer sans publier de version (déclenchement à la main), après learnagement#T-90
- [ ] Corriger chaque rouge ; ce qui vient d'ion-repo se corrige là-bas

## Done when
Une exécution verte de `ci.yml` sur `antoine-tena`.
