# MRDBF : une interface générée depuis la base

État au 2026-12-22, écrit depuis le schéma, les données libres et l'historique git. Seul Flavien
Vernier connaît le projet entier : ce qui est supposé est marqué comme tel, et la page attend sa
relecture (learnagement#T-118).

## En bref

- L'idée : décrire les écrans dans la base, pas dans le code. Un moteur PHP lit la structure des
  tables et quelques requêtes stockées, puis fabrique les pages d'affichage et de modification.
- Le moteur et ses cinq tables **n'existent plus** dans la version de développement.
- Il en reste une pièce, très utilisée : les vues `ExplicitSecondaryKs_*`, et les conventions de
  nommage dont elles dépendent. C'est elle qu'un renommage peut casser.

## Ce qui est constaté

« MRDBF » veut dire « Meta Relational Data Base Framework » (Flavien, 2026-12-09).

### Les tables

Créées par `V0.0.0__schema_init.sql`, supprimées par `V0.3.8__clean_CAS_login.sql`, absentes du
schéma PostgreSQL.

| Table | Ce qu'elle contenait |
|---|---|
| `VIEW_display` | 14 requêtes `SELECT` à afficher en tableau, avec un nom, un groupe (l'onglet) et un ordre |
| `VIEW_updatable` | 7 tables modifiables à l'écran, chacune avec sa requête et deux droits, `allow_insert` et `allow_update` |
| `VIEW_check` | 2 contrôles de cohérence (erreurs de séquençage, surcharge) |
| `VIEW_parameters_of_views` | les filtres choisis par une session : filière, enseignant, semestre… |
| `MRDBF_system_request` | 6 requêtes sur `information_schema` : 4 lisent la structure (tables de liaison, feuilles, liens), 2 contrôlent les noms |

Les nombres viennent de `database/open-data/small_set/V0.0.5__data_small.sql`.

### Le moteur

Du PHP, dans `webApp/rawWebApp/`, encore lisible sur `upstream/main` :

1. `modif.php` lit `VIEW_updatable` et fait un onglet par groupe, un tableau par requête.
2. `functions_filter.php` ajoute au `WHERE` les filtres de la session, d'après les clés étrangères
   de `VIEW_parameters_of_views`.
3. `get_data.php` cherche la clé primaire et les clés étrangères dans `information_schema`. Une clé
   étrangère devient une liste déroulante, qui montre un libellé et non un numéro.
4. `update_table.php` écrit dans la table reçue du formulaire.

Le libellé vient de la vue `ExplicitSecondaryKs_<table>` : elle remplace chaque numéro par le texte
de la clé unique nommée `SECONDARY`, en suivant les clés étrangères.

`update_table.php` colle le nom de la table, des colonnes et les valeurs du formulaire dans le SQL,
sans liste autorisée ni paramètre lié. À ne pas reprendre tel quel.

### Sa disparition

| Date | Commit | Ce qui part |
|---|---|---|
| 2025-09-23 | `e09e8061` | les contrôles de `VIEW_check` passent dans le backend, « deprecated system » |
| 2026-05-03 | `e89be805` | `webApp/rawWebApp/`, le moteur |
| 2026-09-03 | `d89a6b2e` | les cinq tables |
| 2026-11-19 | `b00df00b` | `phpbackend/`, qui lisait encore `VIEW_display` |

## Ce qui s'en sert aujourd'hui

- `launcher/secondary_keys.py` (MySQL) et `secondary_keys_pg.py` (PostgreSQL) construisent les vues
  `ExplicitSecondaryKs_*` à chaque démarrage. Leurs requêtes sur la structure et leurs deux
  contrôles de noms reprennent ceux de `MRDBF_system_request`.
- L'API lit huit de ces vues dans douze fichiers : libellés de promo, d'enseignant, d'étudiant.
- La connexion s'en sert aussi. `user_loader.py` ajoute le libellé de la personne à ses rôles, et
  `provisioning.py` compare le libellé de la promo à celui de `CAS_ETUDIANTS_2_PROMO`.
- Rien ne lit plus `VIEW_*` ni `MRDBF_*`.

## Ce qu'un renommage casserait

| On renomme | Effet |
|---|---|
| une table | sa vue change de nom : toute requête qui la cite échoue |
| une table sans sa clé primaire | avertissement au démarrage : le nom de la clé doit finir comme celui de la table (`LNM_promo`, `id_promo`) |
| l'index `SECONDARY`, ou l'ordre de ses colonnes | le libellé disparaît ou change ; pour la promo, le lien avec le CAS ne trouve plus personne |
| une clé étrangère, sans garder `FK` au début | la table est mal classée ; sa vue reste la même |
| une valeur, comme le nom d'une filière | les libellés changent, donc le lien avec le CAS aussi |
| une colonne hors de `SECONDARY` | rien de ce côté |

Un renommage se fait donc avec ses vues et `CAS_ETUDIANTS_2_PROMO`, dans la même livraison
(learnagement#T-91). Les anciennes tables ne le bloquent pas.

## Ce qui est supposé

- La production tourne peut-être encore sur `upstream/main`, dont le dernier commit est du
  2025-11-24 et qui contient le moteur et ses tables. Non vérifié.
- Le but était de ne plus écrire un écran par table, et peut-être de servir à d'autres bases que
  Learnagement, puisque presque tout se lit dans la structure.
- Le « lignage de données prédictif » dont parle Flavien (learnagement#T-84) pourrait reprendre
  l'idée : des requêtes et des droits stockés en données, donc lisibles par un autre programme.

## Cinq questions pour Flavien

À poser avec learnagement#T-98. En attendant, le fork considère l'ancien moteur comme retiré et ne
garde que les vues `ExplicitSecondaryKs_*`.

1. La production utilise-t-elle encore les écrans de `rawWebApp` et les tables `VIEW_*` ?
2. La suppression des cinq tables est-elle définitive, ou l'idée doit-elle revenir ?
3. Si elle revient : pour quels écrans, et avec quels droits, `allow_insert` et `allow_update` ne
   disant pas pour qui ?
4. Les conventions `SECONDARY`, `FK_…` et `id_<table>` servent-elles à un autre outil que les vues
   `ExplicitSecondaryKs_*` ?
5. Le lignage de données doit-il lire les droits de l'API, les requêtes stockées, ou les deux ?
