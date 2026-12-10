# learnagement#T-39 · La base passe de MySQL à Postgres, à l'identique
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-11-17
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: réunion avec Flavien Vernier, 2026-11-17 ; sa réponse du 2026-12-10 (« migration à l'identique » d'abord)

Même structure, mêmes noms de tables et de colonnes : seul le moteur change. La table mère
(learnagement#T-71), les schémas par domaine et les noms du glossaire (learnagement#T-91)
viennent ensuite, chacun à part. Ce qui sature le serveur se mesure d'abord (learnagement#T-52).
Flavien a commencé sur `dev` (SQL ANSI, `V0.5.0_migration_step_2_postgre.sql`) : le reprendre
(learnagement#T-81) avant tout.

- [ ] Migrations Flyway pour PostgreSQL (learnagement#T-88), triggers et procédures portés
- [ ] Migrer les données (pgloader), sur une copie d'abord
- [ ] Adapter le lanceur (`launcher/db.py` : initialisation, sauvegardes) et les fragments compose
- [ ] Les requêtes de MRDBF (`information_schema`) vérifiées sur PostgreSQL
- [ ] Coordonner avec les étudiants qui travaillent sur le déploiement automatique
- [ ] README : variables d'environnement, commandes du lanceur

## Tests attendus
| Cas | Attendu |
|---|---|
| Base du jeu fictif migrée | même nombre de lignes par table, mêmes sommes sur les colonnes numériques |
| Suite de l'API sur PostgreSQL | les mêmes résultats que sur MySQL |
| Login avec une casse différente | même comportement qu'avant |
