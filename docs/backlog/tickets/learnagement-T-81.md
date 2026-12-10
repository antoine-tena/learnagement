# learnagement#T-81 · Reprendre dev : les .env hors des applications et les tests de Dash
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `launcher/env.py`, `deploy/compose/`, `app/*/.containerignore`, `app/web/config.php`, `app/api/auth/`, `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: le fork continue de reprendre le travail du dépôt d'origine (décidé le 2026-12-09) ; `origin/dev` 09c545f6

Source figée : `git log --no-merges 09c545f6 --not 44441b77 6b6d3f62`, trois commits (f31bc25f,
6f04cdf2, 09c545f6). Les autres branches ont leur ticket : SQLAlchemy (learnagement#T-74), service
IA (learnagement#T-64), sauvegarde (learnagement#T-44).

- [ ] Les `.env` ne sont plus copiés dans les applications : vérifier ce que le fork fait déjà
      (learnagement#T-56) et reprendre ce qui manque (`config.php`, `.dockerignore`)
- [ ] Les tests de Dash qu'il ajoute
- [ ] Mêmes règles de report que learnagement#T-64 : le comportement, pas le texte ;
      `Repris de <sha> (Flavien Vernier).` ; un bilan commit par commit

Refaire ce ticket à chaque avance notable de `dev` (`git fetch`, puis `git log` depuis 09c545f6).
