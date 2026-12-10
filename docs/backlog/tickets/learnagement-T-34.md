# learnagement#T-34 · Plus de JWT dans les URL
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: to verify — `fix/t34-no-jwt-in-urls` (essai en conteneur du serveur Next en HTTPS)
- **Opened**: 2026-10-30
- **Effort**: S · **Owner**: @antoine-tena · **Due**: —
- **Origin**: revue de l'architecture

Le jeton ne passe plus par l'URL : le PHP pose un cookie `lnm_token` (`HttpOnly`, `SameSite=Strict`,
`Secure` en HTTPS), que Dash lit sur le même hôte ; Next ne lisait pas `?jwt_token` et ne le reçoit
plus. `dependance_module.php` n'écrit plus `const token` en JS (`modal.js` passe par le proxy PHP
côté serveur). `nextjs.php`, `lab/javascript/nextjs/container/entrypoint.sh` et
`lab/javascript/nextjs/compose.yaml` activent HTTPS quand `ENV=prod` ou `FRONT_NEXTAUTH_PROTOCOL=https`.

- [x] Vérifié sur des instances jetables le 2026-12-10, en HTTPS (modes `domain` et `local`) et
  en HTTP (mode `none`), trois profils : connexion, passage du PHP à Dash sans jeton dans l'URL,
  navigation, déconnexion.
- [x] La page des dépendances écrit encore le jeton dans son JavaScript
  (`app/web/views/dashboard/dependance_module.php`, `const token`), ce qui annule `HttpOnly` :
  ses appels passent par `utils/apiProxy.php`.
- [x] Transmettre l'authentification autrement : cookie `HttpOnly` et `Secure` sur un même domaine.
- [x] Servir Next en HTTPS.
