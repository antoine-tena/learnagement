# learnagement#T-202 · La CI vérifie aussi le JavaScript du web
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `.github/workflows/ci.yml`, `app/web/package.json` ; migration non ; contrat d'API non
- **Origin**: vu en faisant learnagement#T-107

La CI ne lance pas les tests Node de `app/web/` et n'audite pas ses dépendances, alors que les pages
en livrent neuf depuis learnagement#T-107. `pnpm audit` y signale déjà du haut et du critique.

- [ ] Lancer `pnpm --dir app/web test` et l'audit, installation figée
- [ ] Trier les alertes : livré au navigateur, outil de développement, jamais livré
- [ ] Monter ce qui peut l'être ; aucune dérogation sans l'accord de l'utilisateur

## Files
- `.github/workflows/ci.yml` : edit
- `app/web/package.json` : edit

## Done when
Un test Node rouge ou une faille haute livrée au navigateur fait échouer la CI.
