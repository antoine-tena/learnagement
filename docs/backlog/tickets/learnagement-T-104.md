# learnagement#T-104 · Le lien d'activation d'un compte ouvre une page en production
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: to verify — instance `prod` jetable (`Learnagement.py e2e`), après le démarrage de l'API (learnagement#T-70)
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/`, `app/api/domains/account_activation/` ; migration non ; contrat d'API non
- **Origin**: README (`/activateAccount` sur le front Next), croisé avec la liste des conteneurs de `prod`

La page qui choisit le mot de passe n'existe que dans Next, qui n'est pas lancé en production. Un
compte interne ne peut donc pas y être activé par lien.

## Pistes, à choisir ou à remplacer

- [x] Écrire la page en PHP, à côté de `init_password.php`, qui ne sert plus à rien aujourd'hui
- [x] Le jeton est dans l'adresse : le sortir de l'historique et du `Referer` dès l'ouverture
- [ ] Mot de passe oublié : le même mécanisme peut-il servir ?
- [ ] Le web affiche le lien complet, prêt à copier, à la personne qui vient de créer le jeton
      (décidé ; l'API ne change pas de réponse ; le lien n'est ni journalisé ni mis dans une adresse
      de Learnagement) : **aucun écran web ne crée ce jeton** aujourd'hui, `POST /account-activation`
      n'est appelée que par l'API elle-même. Rien n'a été inventé ; l'écran reste à décider.

Écrit : `/activateAccount` (`app/web/utils/activationRoutes.php`, `utils/activation.php`,
`views/base/activate_account.php`), jeton hors de l'adresse, du `Referer` et du journal d'Apache,
`init_password.php` retirée. Vérifié : les tests du web (fausse API), Apache de l'image `prod`
(en-têtes et journal d'accès), la vraie API sur SQLite avec le web sous `php -S` (mot de passe
posé, lien resservi refusé, règles de longueur). Reste : le critère ci-dessous, sur une instance
`prod` jetable avec MySQL, connexion comprise (non lancé : l'API de `develop` ne démarre pas dans
son conteneur). « Mot de passe oublié » est hors de ce ticket.

## Files

- `app/web/views/base/init_password.php` — edit ou remplacer
- `app/web/index.php` — edit, la route
- `lab/javascript/nextjs/app/activateAccount/page.tsx` — source of truth du comportement

## Done when

Sur une instance `prod` jetable, un compte créé sans mot de passe s'active par son lien puis se
connecte ; un lien déjà utilisé ou expiré affiche un message clair.
