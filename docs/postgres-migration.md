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
- `V0.5.3__mobility_assignment_run.sql` et `V0.5.4__mobility_campaign.sql` : campagne de mobilité ;
- les répétables `R__trigger_init.sql` (séquences et séances), `R__mysql_functions.sql` (fonctions MySQL que l'API emploie), `R__unique_without_case.sql` (unicité sans casse) et `R__identity_sequences.sql` (séquences d'identifiants).

Toute nouvelle migration MySQL à partir de V0.5.0 demande sa version PostgreSQL de même numéro
(`launcher/tests/test_migrations.py`).

Lancer Flyway sur la base PostgreSQL cible (`DB_ENGINE=postgres` sélectionne automatiquement
`database/migrations-postgres/` et l'URL `jdbc:postgresql://...`).

## 3. Transférer les données avec `pgloader`

`pgloader` ne sait pas s'authentifier en `caching_sha2_password`. Sur la **copie** MySQL,
démarrée avec `--mysql-native-password=ON`, lui créer un compte en lecture seule :

```sql
CREATE USER 'pgloader'@'%' IDENTIFIED WITH mysql_native_password BY '<mot de passe temporaire>';
GRANT SELECT ON <db>.* TO 'pgloader'@'%';
```

Exporter les URLs de connexion dans le shell (jamais dans un fichier versionné). `pgloader` ne lit
pas l'entrée standard : la configuration remplie passe par un fichier privé, effacé ensuite.

```bash
export MYSQL_MIGRATION_URL="mysql://pgloader:<pass>@<mysql_host>:3306/<db>"
export POSTGRES_MIGRATION_URL="postgresql://<user>:<pass>@<pg_host>:5432/<db>"

load_file="$(mktemp)"  # droits 600 : il contient les mots de passe
envsubst < database/tools/mysql_to_postgres.load > "$load_file"
pgloader "$load_file"
rm -f "$load_file"
```

La configuration suppose une base MySQL nommée `learnagement` (voir son `ALTER SCHEMA`), et le
compte PostgreSQL doit pouvoir désactiver les triggers (superutilisateur, comme `POSTGRES_USER`
du conteneur).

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

## 5. Ce que la bascule demande encore

`mysql` reste le défaut : une instance existante démarrée avec `DB_ENGINE=postgres` part sur une
base vide. Avant de basculer une instance réelle :

1. Porter la sauvegarde quotidienne (`data_mysql_backup`, `deploy/backup/backup.sh` : `mysqldump`
   et restauration MySQL) à `pg_dump`. Sans elle, le `compose.yaml` de production ne se monte
   pas avec `DB_ENGINE=postgres` (le service de sauvegarde attend `data_mysql`).
2. Répéter la procédure ci-dessus sur une copie de la base de production, API arrêtée pendant la
   copie définitive, puis renseigner les variables `POSTGRES_*` et `DB_ENGINE=postgres`.
3. Garder le volume MySQL tant que le retour en arrière doit rester possible.
4. Prévenir les personnes qui lisent la base avec phpMyAdmin (absent sous PostgreSQL) ou qui
   travaillent sur le déploiement automatique.

Seul écart constaté entre les deux moteurs : une liste que la requête ne trie pas (ou trie sur
des valeurs égales) peut sortir dans un autre ordre.
