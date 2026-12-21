# learnagement#T-104 · Le lien d'activation d'un compte ouvre une page en production
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch fix/t100-t104-t105-php-pages, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/`, `app/api/domains/account_activation/` ; migration non ; contrat d'API non
- **Origin**: README (`/activateAccount` sur le front Next), croisé avec la liste des conteneurs de `prod`

La page qui choisit le mot de passe n'existe que dans Next, qui n'est pas lancé en production. Un
compte interne ne peut donc pas y être activé par lien.

## Pistes, à choisir ou à remplacer

- [ ] Écrire la page en PHP, à côté de `init_password.php`, qui ne sert plus à rien aujourd'hui
- [ ] Le jeton est dans l'adresse : le sortir de l'historique et du `Referer` dès l'ouverture
- [ ] Mot de passe oublié : le même mécanisme peut-il servir ?

## Files

- `app/web/views/base/init_password.php` — edit ou remplacer
- `app/web/index.php` — edit, la route
- `lab/javascript/nextjs/app/activateAccount/page.tsx` — source of truth du comportement

## Done when

Sur une instance `prod` jetable, un compte créé sans mot de passe s'active par son lien puis se
connecte ; un lien déjà utilisé ou expiré affiche un message clair.
