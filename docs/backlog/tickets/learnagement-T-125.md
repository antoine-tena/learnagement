# learnagement#T-125 · Obtenir les vrais groupes CAS de l'université
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `deploy/env.*`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: README de `feature/orchestration`, « Problèmes connus » ; `deploy/env.skeleton`

Les trois variables `CAS_ALLOWED_GROUPS_4_*` contiennent leur propre nom. D'après mariem, une
première connexion par le CAS est alors refusée en 403.

## Pistes, à choisir ou à remplacer

- [ ] Le demander à la DSI en même temps que l'adresse Keycloak (learnagement#T-83)
- [ ] Refuser de démarrer en production tant que ces valeurs sont celles du modèle

## Files

- `deploy/env.skeleton` — edit
- `deploy/env.manifest.toml` — edit, la validation

## Done when

Les valeurs sont chez Flavien, et `start --env prod` nomme la variable restée au modèle.
