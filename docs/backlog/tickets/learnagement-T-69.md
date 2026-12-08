# learnagement#T-69 · Durcir le web : CAS de test, CSRF, en-têtes HTTP
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-09
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `app/web/utils/cas.php`, `app/web/api.php`, `app/web/container/` (Apache), `docs/security/general.md` ; migration non ; contrat d'API non
- **Origin**: revue de sécurité, 2026-12-09

- [ ] Faux tickets CAS : `validateCasTicket()` accepte les tickets `ST-MOCK-…` dès que
      `CAS_MOCK_ENABLED=true`, sans regarder l'environnement. Refuser le mode de test quand
      `ENV=prod` (et le lanceur refuse de générer un `.env` de prod avec `CAS_MOCK_ENABLED=true`) ;
      test qui le prouve
- [ ] CSRF : le contrôle des écritures dans `app/web/api.php` est commenté. Le cookie est
      `SameSite=Strict` : soit activer le contrôle (jeton en session, envoyé par le JavaScript en
      `X-CSRF-Token`), soit supprimer le code mort et écrire pourquoi `SameSite=Strict` suffit dans
      `docs/security/general.md`. Choix argumenté dans le bilan
- [ ] En-têtes HTTP dans la configuration Apache de l'image : `Strict-Transport-Security` (en HTTPS
      seulement), `X-Content-Type-Options: nosniff`, `Referrer-Policy`, et une
      `Content-Security-Policy` d'abord en `Report-Only` (les cartes chargent des scripts tiers)
- [ ] `docs/security/general.md` est en retard : sauvegardes et limite des tentatives de connexion
      existent maintenant ; mettre la liste « Points non garantis » à jour
