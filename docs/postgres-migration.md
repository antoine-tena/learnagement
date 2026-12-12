# Migration MySQL 8.4 → PostgreSQL 17 (learnagement#T-39)

Cette procédure migre la base Learnagement **à l'identique** (mêmes tables, mêmes colonnes,
mêmes triggers et procédures) de MySQL 8.4 vers PostgreSQL 17.

> [!IMPORTANT]
> Toujours exécuter la migration **sur une copie isolée d'abord** (jeu fictif ou sauvegarde
> restaurée hors production), jamais directement sur la base de production en service.

## 1. Préparer une copie isolée

1. Créer une sauvegarde MySQL (`python Learnagement.py backupdb`) ou générer un jeu fictif
   (`python Learnagement.py fake-data --size small --seed 2026`).
2. Restaurer cette sauvegarde dans une instance MySQL temporaire (copie).
3. Démarrer un conteneur PostgreSQL 17 cible (`DB_ENGINE=postgres` dans `.env` de l'instance
   de test, fragment `deploy/compose/data_postgres.yml`).

## 2. Appliquer le schéma Flyway PostgreSQL

Le répertoire `database/migrations-postgres/` contient :
- `V0.4.6__schema_init_postgres.sql` : schéma complet à l'identique de MySQL v0.4.6 ;
- `V0.4.7__person_in_one_table_postgres.sql` : fonction `assert_person_in_one_table` et triggers ;
- `V0.5.0__migration_step_2_postgre.sql` : renommages `LNM_stage.intitule`, `MOB_filiere_quota.id_filiere_quota`, `MOB_wish` (aligné sur T-93) ;
- `V0.5.1__renumber_person_ids.sql` et `V0.5.2__person_id_no_auto_increment_and_view.sql` : portage de T-71 (numéros de personnes disjoints, fin de l'identité, vue `account_id`) ;
- `R__trigger_init.sql` : triggers de génération de séquences et séances.

Lancer Flyway sur la base PostgreSQL cible (`DB_ENGINE=postgres` sélectionne automatiquement
`database/migrations-postgres/` et l'URL `jdbc:postgresql://...`).

## 3. Transférer les données avec `pgloader`

Exporter les URLs de connexion dans le shell (jamais dans un fichier versionné) :

```bash
export MYSQL_MIGRATION_URL="mysql://<user>:<pass>@<mysql_host>:3306/<db>"
export POSTGRES_MIGRATION_URL="postgresql://<user>:<pass>@<pg_host>:5432/<db>"

envsubst < database/tools/mysql_to_postgres.load | pgloader -
```

La configuration `database/tools/mysql_to_postgres.load` :
- transfère uniquement les données (`data only`, `truncate`) ;
- désactive les triggers pendant le chargement (`disable triggers`) ;
- recale toutes les séquences d'identité (`reset sequences`) ;
- exclut `flyway_schema_history` et les vues `ExplicitSecondaryKs_*` (recréées par le lanceur).

## 4. Recréer les vues secondaires et vérifier l'intégrité

1. Recréer les vues `ExplicitSecondaryKs_*` via le lanceur (`DB_ENGINE=postgres`).
2. Vérifier le nombre de lignes par table et les sommes sur toutes les colonnes numériques :

```bash
uv --directory app/api run python ../../database/tools/verify_pg_migration.py \
    --mysql-url "mysql+mysqlconnector://<user>:<pass>@<mysql_host>:3306/<db>" \
    --postgres-url "postgresql+psycopg://<user>:<pass>@<pg_host>:5432/<db>"
```

3. Lancer la suite de tests de l'API sur la base PostgreSQL migrée et vérifier la connexion
   avec un login de casse différente (`LOWER(login)`).
