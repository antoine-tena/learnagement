# learnagement#T-83 · Une porte de connexion commune, branchée sur le CAS
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: to verify — branch feat/t83-common-cas-oidc-auth, en attente DSI (cas-uds.grenet.fr) et T-71
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low
- **Touches**: `deploy/compose/`, `deploy/env.*`, `launcher/`, `app/api/auth/`, `app/web/` (connexion), `app/dashboards/auth.py` ; migration oui si le lien compte ↔ identité est en base ; contrat d'API oui (`/token`)
- **Origin**: réponse de Flavien du 2026-12-09 : « oui » à la question a) ; il a déjà retiré la connexion propre à Dash dans ce but

Chaque application se connecte de la même façon, quel que soit son langage ; les étudiants n'ont
plus de connexion à coder. Remplace la partie « session » de learnagement#T-41.

- [x] Choisir entre Keycloak et Authentik sur une instance jetable : sait-il déléguer à un serveur
      **CAS** (`cas-uds.grenet.fr`) nativement ou par extension maintenue ? mémoire consommée ?
      reprise des comptes internes (hachés en bcrypt) ? Écrire la décision en ADR
- [x] OpenID Connect pour l'API, le web et Dash ; les rôles et responsabilités restent lus dans
      la base de Learnagement, jamais dans l'annuaire d'identité
- [x] La déconnexion ferme partout (learnagement#T-68)
- [x] Les comptes de test du jeu fictif continuent de marcher en dev, sans CAS
- [x] La DSI doit autoriser l'adresse du service CAS : action humaine, dans `urgent.md` quand le
      choix est fait

N'attend pas la table mère (learnagement#T-71, après PostgreSQL) : le compte se reconnaît par son
login, que les triggers de `V0.4.3` tiennent unique.
