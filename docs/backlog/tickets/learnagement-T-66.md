# learnagement#T-66 · L'API ne modifie plus le schéma de la base à son démarrage
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-09
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/app.py`, `app/api/init/`, `launcher/db.py`, `deploy/compose/data_mysql.yml`, `database/` ; migration oui (droits du compte de l'API) ; contrat d'API non
- **Origin**: bilan de learnagement#T-63, 2026-12-09

`python app.py`, la commande de l'image de l'API (compose et Kubernetes), appelle `init.init()`
avant uvicorn : à chaque démarrage, elle exécute un `CREATE OR REPLACE VIEW ExplicitSecondaryKs_*`
par table. L'API a donc besoin de droits sur le schéma. Le compte `MYSQL_USER_LOGIN`, créé par
l'image MySQL, a tous les droits sur la base, `DROP` compris : une injection SQL dans une route
aurait les mêmes droits. Comportement de Flavien, à lui signaler dans la PR.

- [ ] Reproduire d'abord : un test qui échoue tant que le démarrage de l'API exécute du DDL
- [ ] Les vues `ExplicitSecondaryKs_*` sont créées par le lanceur (initialisation et
      `start` après une migration), plus par l'API ; leurs avertissements (`init.table_without_secondary_key`,
      `init.primary_key_misnamed`) partent avec elles
- [ ] Un compte MySQL pour l'API limité à `SELECT`, `INSERT`, `UPDATE`, `DELETE` (et `EXECUTE` si
      une procédure l'exige) ; le compte qui a tous les droits reste au lanceur et aux migrations
- [ ] Une instance existante passe au nouveau compte au démarrage suivant, sans perte d'accès à la
      base ; essayé sur une MySQL 8.4 jetable avec le jeu fictif, jamais sur la base de prod
- [ ] README (« Changements d'interface ») : la nouvelle variable du compte, et ce qui change pour
      une instance existante
