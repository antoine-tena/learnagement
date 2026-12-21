# learnagement#T-173 · Rembourser la dette de typage de l'API et de Dash
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/`, `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: `app/api/pyproject.toml` : une quarantaine de modules avec des codes d'erreur ignorés

La dette vise surtout l'authentification et les droits, là où une erreur de type coûte le plus.

## Pistes, à choisir ou à remplacer

- [ ] Commencer par `access_control` et `auth`
- [ ] Dash n'est pas en mode strict : un paquet à la fois
- [ ] Un compteur qui ne fait que baisser, dans `charter.toml`

## Files

- `app/api/pyproject.toml` — edit
- `app/dashboards/pyproject.toml` — edit

## Done when

Les modules des droits et de la connexion sortent de la liste, sans `Any` ajouté pour y arriver.
