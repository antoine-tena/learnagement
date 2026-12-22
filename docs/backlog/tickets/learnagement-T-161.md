# learnagement#T-161 · Le rôle ne se lit plus dans le navigateur
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress — branch fix/t161-t210-dash-token-homonyms, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: trois « ToDo must be moved to session » dans `app/dashboards/main.py`

Dash garde le jeton, l'identifiant, le rôle et le statut dans des blocs que le navigateur peut
modifier. L'API revérifie les droits, donc rien ne fuit a priori, mais le cookie `HttpOnly` perd son
intérêt si le jeton est recopié dans la page.

## Pistes, à choisir ou à remplacer

- [ ] Vérifier d'abord : que voit-on en changeant le rôle à la main ?
- [ ] Lire le jeton côté serveur à chaque appel, sans jamais l'envoyer à la page

## Files

- `app/dashboards/main.py` — edit
- `app/dashboards/auth.py` — source of truth de la lecture du jeton
- `app/dashboards/tests/test_auth.py` — test

## Done when

Le jeton n'apparaît dans aucune réponse de Dash, et changer le rôle dans le navigateur ne change
rien.
