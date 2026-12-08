# learnagement#T-68 · La déconnexion invalide vraiment le jeton
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-09
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/auth/`, `app/web/utils/auth.php` ; migration oui si la liste des jetons révoqués est en base ; contrat d'API oui (`/logout`)
- **Origin**: revue de sécurité, 2026-12-09

`POST /logout` de l'API répond `{"message": "Logout page in construction"}` : le PHP efface le
cookie `lnm_token`, mais un jeton déjà copié reste valable jusqu'à son `exp` (`SESSION_TIMEOUT`,
900 s).

- [ ] Reproduire d'abord : test pytest qui se connecte, appelle `/logout`, puis réutilise le jeton
      sur une route protégée et attend 401 (il échoue aujourd'hui)
- [ ] Chaque jeton porte un `jti` ; `/logout` le révoque jusqu'à son `exp`, et la dépendance qui
      lit le jeton refuse un `jti` révoqué. Stockage : une table de révocation purgée à l'expiration
      (migration à part, sans logique métier), pas un état en mémoire qui ne survit pas à plusieurs
      workers
- [ ] `app/web/utils/auth.php` appelle `/logout` de l'API avant d'effacer le cookie
- [ ] README : la route `/logout` change de réponse
