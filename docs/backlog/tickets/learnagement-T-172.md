# learnagement#T-172 · Monter PHPStan d'un niveau à la fois
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/` ; migration non ; contrat d'API non
- **Origin**: `app/web/phpstan.neon` : niveau 0, avec une liste d'erreurs tolérées

Au niveau 0, PHPStan ne voit ni les types faux ni les valeurs absentes. Les erreurs du PHP se
découvrent donc dans le navigateur.

## Pistes, à choisir ou à remplacer

- [ ] Vider d'abord la liste tolérée, puis un niveau par branche
- [ ] S'arrêter où ? Le niveau 5 est un bon premier but
- [ ] Aucun changement de comportement

## Files

- `app/web/phpstan-baseline.neon` — edit
- `app/web/tools/run.sh` — source of truth de la commande

## Done when

Un niveau gagné et tenu par la CI, la liste tolérée plus courte qu'avant.
