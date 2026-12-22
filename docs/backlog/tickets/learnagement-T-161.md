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

- [x] Vérifier d'abord : que voit-on en changeant le rôle à la main ?
      Constaté le 2026-12-22 (`tests/test_server_side_identity.py`, rouge avant la correction) :
      un enseignant qui mettait `etudiant` et un autre numéro dans la page faisait appeler l'API
      avec ces valeurs (l'API revérifie les droits). Le jeton était dans la réponse de la page et
      recopié dans le cookie de session Flask, signé mais lisible.
- [x] Lire le jeton côté serveur à chaque appel, sans jamais l'envoyer à la page

Décidé le 2026-12-22 : les blocs `token`, `user_id`, `role` et `status` sont retirés ;
`app/dashboards/identity.py` les lit dans le cookie `lnm_token` à chaque callback. Un seul bloc
reste, `session_ready`, sans valeur utile : il relance les callbacks à l'ouverture de la page.
Vérifié dans Chromium avec une API factice : aucune des réponses de Dash ne porte le jeton, et le
seul cookie est `lnm_token`.

## Files

- `app/dashboards/main.py` — edit
- `app/dashboards/auth.py` — source of truth de la lecture du jeton
- `app/dashboards/tests/test_auth.py` — test

## Done when

Le jeton n'apparaît dans aucune réponse de Dash, et changer le rôle dans le navigateur ne change
rien.
