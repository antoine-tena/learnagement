# learnagement#T-57 · Post-release · vérifier /.env en production et changer les secrets
- **Type**: task
- **Priority**: 🔴 critical
- **Status**: blocked — waiting for Flavien (la release qui porte learnagement#T-56)
- **Opened**: 2026-12-08
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low · agy gemini-4-hydrogen low
- **Touches**: aucune app ; migration non ; contrat d'API non ; production seulement
- **Origin**: learnagement#T-56

La production d'avant learnagement#T-56 copie le `.env` (mots de passe MySQL, clé JWT, jeton
CAS) dans `webApp/` et `phpbackend/`, servis par Apache sans règle contre `/.env`. Une fois la
release faite, il faut confirmer que la fuite est fermée et rendre inutiles les secrets lus.

Réponse de Flavien du 2026-12-09 : « réglé », le `.env` ne va plus dans les dossiers des
applications. Vérifié le même jour : corrigé seulement sur `origin/refactor/sqlalchemy_migration`,
pas sur `origin/dev` ni `origin/main`. Il ne dit rien des logs ni du changement des secrets :
tout ce ticket reste à faire.

- [ ] Sur chaque port web de la production, `curl -s -o /dev/null -w '%{http_code}' <url>/.env`
      répond 403 (ou 404)
- [ ] Les logs d'Apache d'avant la release : des `GET /.env` en 200 ? Noter la date du premier
- [ ] Changer les secrets du `.env` (mot de passe MySQL, `JWT_SIGNING_KEY`, jeton CAS),
      relancer l'instance, vérifier la connexion
- [ ] Supprimer la note « À faire en production » du README et la ligne de `urgent.md`

## Files
- `README.md` : edit (retirer la note pour Flavien une fois fait)
- `docs/backlog/urgent.md` : edit
- `deploy/env.skeleton` : source of truth (les noms des secrets)

## Done when
`/.env` répond 403 sur la production et les secrets ont été changés, ou les logs montrent
qu'il n'a jamais été lu (alors seulement, les garder est un choix de Flavien).
