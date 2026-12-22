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

- [x] Tout de suite : `API_WORKERS=1` en production, le temps du vrai correctif ?
      Décidé le 2026-12-22 : non, `API_WORKERS=2` reste, le correctif est là.
- [x] Où compter : Redis (déjà écrit par mariem), le Valkey de GlitchTip, ou une table de la base ?
      Décidé le 2026-12-22 : une table de la base, `LNM_throttle_counter` (`V0.5.12`). La production
      n'a ni Redis ni autre magasin partagé pour l'API : le Valkey de `deploy/compose/` est celui de
      GlitchTip, la surveillance ne doit pas devenir un service de la connexion. La base est lue par
      tous les processus et tous les réplicas, et la connexion en dépend déjà. Les deux limites y
      sont : échecs de mot de passe et débit des routes publiques. Ses clés sont des empreintes HMAC
      (ni login ni adresse en clair), ses lignes vivent une heure au plus, puis sont purgées au
      passage d'une connexion.
- [x] Que faire si ce stockage tombe : refuser les connexions, ou revenir au compteur local ?
      Décidé le 2026-12-22 : revenir au compteur en mémoire de chaque processus, mêmes seuils, avec
      l'erreur `auth.throttle_store_unavailable` au journal. Refuser verrouillerait tout le monde
      pour une table absente ou un droit manquant ; au pire on retrouve la limite d'avant (un
      compteur par processus). Un verrou pris pendant la panne reste appliqué par le processus qui
      l'a pris.

Décidé le 2026-12-22 : `test_alphabetical_order_follows_versions` est retiré
(`launcher/tests/test_migrations.py`). Il refusait tout correctif à deux chiffres (`V0.5.12` passe
avant `V0.5.2` par nom), alors qu'aucun outil n'applique les migrations par nom : Flyway les classe
par numéro.

## Files

- `app/api/auth/login_throttle.py` — edit
- `app/api/core/rate_limit.py` — déplacé en `app/api/auth/rate_limit.py` (`core` ne lit pas la base)
- `deploy/env.prod` — edit, `API_WORKERS`
- `app/api/tests/test_login_throttle.py` — test

## Done when

Avec deux processus, le 6e échec d'un même compte et d'une même adresse reçoit 429, quel que soit le
processus qui répond.
