# database

Le schéma MySQL et les données qui le remplissent au premier lancement.

| Dossier | Suivi par git | Contenu |
| --- | --- | --- |
| `migrations/` | oui | Le schéma, en scripts SQL versionnés. |
| `open-data/` | oui | Les jeux de données libres : formations publiques, petits jeux d'exemple, jeu de test ([Readme](open-data/Readme.md)). |
| `fake-data/` | oui | Le README du jeu fictif, généré par `python Learnagement.py fake-data` ([README](fake-data/README.md)). |
| `tools/` | oui | Scripts ponctuels d'import et d'entretien (ci-dessous). |
| `data/` | **non, privé** | Les données de départ de l'instance. Ne jamais publier. |
| `backup/` | **non, privé** | Les sauvegardes locales. Ne jamais publier. |
| `docker-entrypoint-initdb.d/` | non | Données privées préparées par `insertPrivateData.py` pour le premier lancement. |

## Comment la base naît

Au `python Learnagement.py start`, le lanceur (`launcher/db.py`, `launcher/flyway.py`) :

1. crée `data/` s'il manque et propose le jeu fictif (hors production) ;
2. lance `insertPrivateData.py`, qui copie les fichiers de `data/` dans `docker-entrypoint-initdb.d/` ;
3. démarre MySQL, pose une `baseline` Flyway si la base existait sans `flyway_schema_history`, puis exécute le service `flyway` (`migrate`) avant l'API ;
4. charge les fichiers de `docker-entrypoint-initdb.d/` si la base était neuve.

Pour rejouer l'initialisation : `python Learnagement.py start --from_scratch` (irréversible,
instance arrêtée). Les migrations suivantes de `migrations/` sont appliquées à chaque `start`.

## Les migrations

- Nom : `V<majeur>.<mineur>.<correctif>__<sujet>.sql`, exécutés dans l'ordre du nom.
- Une migration publiée ne change plus : on corrige par une nouvelle.
- Un commit de migration ne mélange jamais schéma et logique métier.
- Les tables gardent leur préfixe et leur casse (`LNM_`, `MAQUETTE_`, `APC_`, `MOB_`…) ; leur sens
  est dans le [glossaire](../docs/glossary.md).
- `R__trigger_init.sql` (migration répétable) passe après toutes les migrations versionnées : les triggers en dernier.

Le passage à Postgres est à l'étude (learnagement#T-39) ; les migrations sont appliquées par
Flyway (learnagement#T-88).

## `tools/`

| Fichier | Rôle |
| --- | --- |
| `ade2sql.py` | Les séances d'un export ADE vers la base. |
| `mobilitymap2sql.py` | Le CSV des universités partenaires vers un SQL de `open-data/`. |
| `createDB.py`, `config.skeleton` | Créer une base hors conteneur (copier `config.skeleton` en `config.py`). |
| `dumpDB.sh` | Un export ponctuel de la base. |
| `people_in_several_tables.sql` | Les personnes présentes dans plusieurs tables, sans données personnelles affichées. |

La sauvegarde quotidienne de la prod n'est pas ici : [deploy/backup/](../deploy/README.md).
