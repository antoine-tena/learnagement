# learnagement#T-39 · La base passe de MySQL à Postgres, à l'identique
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: to verify — sur une copie de la base de production, une fois la sauvegarde portée à `pg_dump`
- **Opened**: 2026-11-17
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: réunion avec Flavien Vernier, 2026-11-17 ; sa réponse du 2026-12-10 (« migration à l'identique » d'abord)

Même structure, mêmes noms de tables et de colonnes : seul le moteur change. La table mère
(learnagement#T-71), les schémas par domaine et les noms du glossaire (learnagement#T-91)
viennent ensuite, chacun à part. Ce qui sature le serveur se mesure d'abord (learnagement#T-52).
Flavien a commencé sur `dev` (SQL ANSI, `V0.5.0_migration_step_2_postgre.sql`) : le reprendre
(learnagement#T-81) avant tout.

- [x] Migrations Flyway pour PostgreSQL 17 (`database/migrations-postgres/`), triggers et procédures portés
- [x] Configuration `pgloader` (`database/tools/mysql_to_postgres.load`), contrôle d'intégrité (`database/tools/verify_pg_migration.py`) et procédure sur copie (`docs/postgres-migration.md`)
- [x] Adapter le lanceur (`launcher/db.py`, `db_client.py`, `db_postgres.py`, `flyway.py`, `secondary_keys*.py`) et les fragments compose (`deploy/compose/data_postgres.yml`, `flyway.yml`, `app/api/compose.yaml`) derrière `DB_ENGINE=postgres` (défaut `mysql` conservé)
- [x] Requêtes `information_schema` (`current_schema()`) et casse des logins (`LOWER(login)`) vérifiées et testées
- [x] Valider sur un conteneur PostgreSQL 17 : Flyway, `pgloader` sur une copie du jeu fictif, routes de lecture et 110 appels d'écriture comparés entre les deux moteurs (seul écart : l'ordre des listes non triées), suite de l'API verte
- [ ] Porter la sauvegarde quotidienne à `pg_dump`, puis répéter la procédure sur une copie de la base de production (`docs/postgres-migration.md`, partie 5)
- [ ] Basculer : `mysql` reste le moteur par défaut d'ici là, une instance existante partirait sinon d'une base vide
- [ ] Coordonner avec les étudiants qui travaillent sur le déploiement automatique
- [x] README : variables d'environnement (`DB_ENGINE`, `POSTGRES_*`), procédure et commandes du lanceur

## Tests attendus
| Cas | Attendu |
|---|---|
| Base du jeu fictif migrée | même nombre de lignes par table, mêmes sommes sur les colonnes numériques |
| Suite de l'API sur PostgreSQL | les mêmes résultats que sur MySQL |
| Login avec une casse différente | même comportement qu'avant |
