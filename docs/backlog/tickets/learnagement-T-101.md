# learnagement#T-101 · La limite de mots de passe faux est partagée entre les processus de l'API
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch fix/t101-shared-login-throttle, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/auth/`, `app/api/core/rate_limit.py`, `deploy/` ; migration à décider ; contrat d'API non
- **Origin**: branche `feature/orchestration` (mariem, 2026-12-18) croisée avec `deploy/env.prod`

`login_throttle.py` et `rate_limit.py` comptent en mémoire, « une seule instance d'uvicorn » d'après
leur commentaire et le README. Or `deploy/env.prod` lance `API_WORKERS=2` : chaque processus compte
de son côté, un attaquant a jusqu'à deux fois plus d'essais.

## Pistes, à choisir ou à remplacer

- [ ] Tout de suite : `API_WORKERS=1` en production, le temps du vrai correctif ?
- [ ] Où compter : Redis (déjà écrit par mariem), le Valkey de GlitchTip, ou une table de la base ?
- [ ] Que faire si ce stockage tombe : refuser les connexions, ou revenir au compteur local ?

## Files

- `app/api/auth/login_throttle.py` — edit
- `app/api/core/rate_limit.py` — edit
- `deploy/env.prod` — edit, `API_WORKERS`
- `app/api/tests/test_login_throttle.py` — test

## Done when

Avec deux processus, le 6e échec d'un même compte et d'une même adresse reçoit 429, quel que soit le
processus qui répond.
