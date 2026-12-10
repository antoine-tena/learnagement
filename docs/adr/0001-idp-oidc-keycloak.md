# 0001 · Keycloak comme fournisseur OpenID Connect commun, délégué au CAS

- **Date** : 2026-12-10
- **Statut** : Acceptée
- **Ticket** : `learnagement#T-83`

## Contexte

Learnagement s'appuie sur plusieurs applications (`app/web/` en PHP, `app/api/` en FastAPI,
`app/dashboards/` en Dash/Flask, et les prototypes `lab/`). Jusqu'ici, la connexion CAS
(`cas-uds.grenet.fr`) était codée en PHP (`apereo/phpcas` et `utils/cas.php`), l'API exposait un
endpoint interne `/token-cas` protégé par `CAS_SERVICE_TOKEN` ainsi que `/token` (bcrypt + HS256),
et Dash lisait un cookie `lnm_token` posé par PHP. Chaque nouvelle application devait réimplémenter
ou contourner l'authentification.

On souhaite une porte de connexion commune en **OpenID Connect (OIDC)** pour l'API, le web et Dash,
branchée sur le serveur CAS de l'USMB (`cas-uds.grenet.fr`) en production, tout en :
1. gardant les rôles et responsabilités exclusivement dans la base MySQL de Learnagement ;
2. conservant le fonctionnement des comptes de test du jeu fictif en développement, sans CAS ;
3. fermant la session partout à la déconnexion (`learnagement#T-68`).

## Options évaluées

### 1. Keycloak (`quay.io/keycloak/keycloak`, Quarkus 26.x)
- **Délégation à `cas-uds.grenet.fr`** : pas de support natif du protocole CAS XML en tant que
  fournisseur d'identité amont, mais l'extension SPI maintenue
  [`RoboJackets/keycloak-cas`](https://github.com/RoboJackets/keycloak-cas) ajoute CAS 1.0/2.0/3.0
  comme Identity Provider dans Keycloak (et si la DSI expose OIDC ou SAML sur `cas-uds.grenet.fr`,
  Keycloak les gère nativement).
- **Mémoire consommée** : ~600–700 Mo au repos dans **un seul conteneur** (hors base de données),
  ~850 Mo–1,2 Go sous charge.
- **Reprise des comptes internes (bcrypt)** : Keycloak utilise Argon2/PBKDF2 par défaut, mais
  supporte l'import des hachages bcrypt (`$2b$` / `$2y$`) via un `PasswordHashProvider` SPI
  (`keycloak-bcrypt`) avec ré-encodage transparent à la première connexion, ou le maintien de
  `/token` en développement.

### 2. Authentik
- **Délégation à `cas-uds.grenet.fr`** : sa source « Apereo CAS » repose sur OAuth2/OIDC ; elle ne
  parle pas nativement le protocole CAS ticket XML (`/login` + `/serviceValidate`) sans passerelle
  externe, ce qui imposerait à la DSI d'enregistrer un client OAuth2/OIDC dédié sur le CAS.
- **Mémoire consommée** : ~850 Mo–1,1 Go au repos (~1,1–1,4 Go sous charge) répartis sur
  **plusieurs conteneurs** (`server` + `worker` + `postgresql`).
- **Reprise des comptes internes (bcrypt)** : attend le format Django `bcrypt_sha256` plutôt que le
  bcrypt brut `$2a$/$2b$/$2y$`.

## Décision

**Retenir Keycloak** comme fournisseur d'identité OpenID Connect commun :
- Un seul conteneur supplémentaire (`deploy/compose/keycloak.yml`) ;
- Standard OIDC complet (`.well-known/openid-configuration`, JWKS RS256, `end_session_endpoint` pour
  la déconnexion globale) ;
- Délégation possible vers `cas-uds.grenet.fr` via `keycloak-cas` (simple autorisation de l'URL de
  service côté DSI, sans imposer OIDC sur le CAS) ou OIDC natif si la DSI le préfère ;
- Les rôles et responsabilités **restent lus uniquement dans la base Learnagement**
  (`app/api/api/dependencies/user_loader.py`), jamais dans les claims du répertoire d'identité ;
- En développement (`OIDC_ENABLED=false` par défaut), `/token` et les comptes de test du jeu fictif
  continuent de fonctionner sans conteneur Keycloak ni serveur CAS.

## Conséquences et coûts

- Ajout d'un fragment `deploy/compose/keycloak.yml`, d'un realm modèle
  `deploy/keycloak/realm-learnagement.json`, et des variables `OIDC_*` / `KEYCLOAK_*` dans
  `deploy/env.skeleton` et `launcher/`.
- Empreinte mémoire supplémentaire d'environ 600–700 Mo en production lorsque Keycloak est activé.
- L'extension `keycloak-cas` devra être embarquée dans l'image Keycloak de production et maintenue à
  la même version majeure que Keycloak.
- **Action humaine requise** : la DSI de l'USMB doit autoriser l'adresse de redirection CAS du
  service Keycloak sur `cas-uds.grenet.fr` (`docs/backlog/urgent.md`).
