# learnagement
Learnagement (Learning management) est un outil d'intégration de données de l'enseignement.
Il a pour but fonctionnel de faire le pont entre étudiants, enseignants et administratifs.
Il est principalement développé par les étudiants de l'USMB, ceux de la filière IDU de Polytech Annecy dans le cadre d'un apprentissage par projet et ceux de Licence de l'UFR SCEM dans le cadre de projets.

L'App Web s'organise autour de différents objectifs enrichis par les axes de développement choisi par les étudiants, enseignants et services administratifs : la gestion du planning prévisionnel des enseignants, la cohérence entre le MCCC, le prévisionnel et la planification réelle, la gestion des absences des étudiants...



> [!IMPORTANT]
> **À faire en production (Flavien)**. Ce bloc disparaît quand tout est fait.
>
> - **Le `.env` est lisible sur le web (learnagement#T-56, critique).** La version en production
>   (`main`) copie le `.env` (mots de passe MySQL, clé JWT, jeton CAS) dans `webApp/` et
>   `phpbackend/`, servis tels quels par Apache, et rien ne bloque `/.env`. Dès la release qui
>   contient le correctif : ouvrir `/.env` sur les deux ports web de la production (`…0080`,
>   `…0081`) pour confirmer un 403. S'il était lisible avant, **changer tous les secrets du `.env`**
>   (`rotate-secrets`, [docs/prod.md](docs/prod.md#changer-tous-les-secrets)).
> - **Les sauvegardes restent sur le serveur (learnagement#T-44).** Choisir une destination acceptée pour
>   des données personnelles (`BACKUP_REPOSITORY` ou montage hôte), puis la brancher (`docs/prod.md`,
>   « Brancher une destination ») ; choisir aussi où arrive l'alerte d'un échec (`BACKUP_ALERT_URL`).

## Prérequis
OS X, Unix or Windows,
[Podman](https://podman.io/docs/installation) ou [Docker](https://docs.docker.com/get-docker/), au choix,
Python 3.14 ou plus,
[uv](https://docs.astral.sh/uv/getting-started/installation/).

## Installation et lancement

### Dev Mode (Bootstrap)

Création de l'environnement, installation ou mise à jour des dépendances, lancement de l'app
```bash
python3 bootstrap.py
```
L'environnement sera créé dans /.venv. Le bootstrap installe aussi des hooks git (post-commit,
post-merge, post-rewrite) qui écrivent le commit courant dans `.env.git` (`GIT_COMMIT`).
Hors production, il installe aussi le hook de pré-commit (avec `uv tool install` : `pre-commit`
et `ion-repo`, qui fournit `charter`) : avant chaque commit, la mise en forme est corrigée et les
règles de `charter.toml` vérifiées sur les fichiers commités. Le PHP de `app/web/` se vérifie par
`app/web/tools/run.sh` (le PHP de la machine, sinon podman), son JavaScript par pnpm ;
`app/api/openapi.json` est le schéma de l'API, réécrit par
`cd app/api && uv run python -m tools.export_openapi --output openapi.json`.

### Dev Mode (a la mano)

L'app se lance avec podman (`podman machine start` sous macOS et Windows) ou docker : le lanceur prend
podman s'il est installé, sinon docker. `uv run` prépare l'environnement :
```bash
uv run python Learnagement.py start
```

To configure your instance, edit specific ".env_XXX.env" files and restarts the app with:
```bash
uv run python Learnagement.py start --env XXX
```

Au lancement, le lanceur écrit `deploy/compose.yaml` à partir des fragments : le `compose.yaml`
de chaque application (`app/api/`, `app/web/`, `app/dashboards/`, et `lab/javascript/nextjs/`
seulement en dev) et ceux de `deploy/compose/` (MySQL, sa sauvegarde, phpMyAdmin), attend que chaque conteneur réponde à
sa sonde `/health`, puis arrête l'instance quand `podman compose up` se termine. Sans terminal
interactif, il refuse de demander les mots de passe.

**Changement d'interface (novembre 2026)** : les dossiers ont pris leur place cible
(`docs/architecture.md`) : `backend/` est devenu `app/api/`, `web/` `app/web/`, `dashboards/`
`app/dashboards/`, `scraping/` `app/importers/`, `assistant/` `app/assistant/`, `db/` `database/`,
`docker/` et `config/` `deploy/`, `frontend/` `lab/javascript/nextjs/`, `openapi.json`
`app/api/openapi.json`, `certs/` `deploy/certs/`. Les routes, les noms des variables
d'environnement et les commandes du lanceur ne changent pas. Chaque ancien chemin, et ce qu'une instance ou une branche en cours doit
faire : [docs/moved.md](docs/moved.md).

**Changement d'interface (novembre 2026)** : le conteneur MySQL s'appelle désormais
`learnagement_data_mysql_<instance>`. Une instance existante corrige `MYSQL_SERVER` dans son `.env`
(ou régénère son environnement), et son `deploy/compose.yaml` est réécrit à chaque lancement.

**Podman ou docker** : `DOCKER_COMMAND=auto` et `DOCKER_COMPOSE_COMMAND=auto` (le défaut)
prennent podman s'il est installé, sinon docker, avec sa compose. Pour forcer un outil, mettre
dans le `.env` de l'instance `DOCKER_COMMAND=docker` et `DOCKER_COMPOSE_COMMAND="docker compose"`
(ou `podman`, `"podman compose"`, `podman-compose`). La compose écrite s'appelle
`deploy/compose.yaml` (avant novembre 2026 : `docker-compose.yml`). Les images se construisent depuis le `Containerfile` de chaque application.

For any help
```bash
uv run python Learnagement.py --help
```

### Projets du lab (`lab`)
```bash
uv run python Learnagement.py lab new <modèle> <nom>
uv run python Learnagement.py lab run <nom>
uv run python Learnagement.py lab check <nom>
uv run python Learnagement.py lab promote <nom>
```
Les modèles disponibles sont `php/vanilla` et `python/dash` ([détails](lab/README.md)).
La fiche `learnagement.toml` déclare `name`, `title`, `roles`, `api`, `port`, `test` et `owner`.

`lab run` affiche l'adresse du web : on s'y connecte avec un compte du jeu fictif, puis on ouvre le
projet depuis le menu, sur `https://<nom>.localhost`. Le temps de l'essai, Traefik passe en mode
`local` avec `DOMAIN=localhost`, sur les ports 18080 et 18443 quand podman sans root ne peut pas
ouvrir 80 et 443 ; le `.env` retrouve ensuite ses valeurs. Il refuse une instance de production ou
déjà lancée. Le navigateur signale le certificat local : c'est attendu.

En production, un projet de `app/projects/` demande le mode Traefik `domain` et une entrée DNS `*`.

### Production Mode

Installer, mettre à jour, restaurer, réagir à une panne, pas à pas :
[le carnet d'exploitation](docs/runbook.md).

Generate environment
```bash
python bootstrap.py generate-env --env prod
```

Edit the .env file to configure your instance.

Generate self certificate (reads the .env):
```bash
uv run python -m launcher.security
```

Run with prod environnement (secure):
```bash
uv run python Learnagement.py start --env prod
```
Le démarrage demande le mode de Traefik : `local` (par défaut, une autorité de certification
locale à installer sur les postes) ou `domain` (Let's Encrypt, demande `DOMAIN` et `ACME_EMAIL`).
En mode `domain`, le web répond sur `www.<domaine>` et Dash sur `www.<domaine>/dash/`. En mode
`local`, le web répond sur `www.<hôte>` et Dash sur `dash.<hôte>`, ou chacun sur son port
(`FRONT_PHP_PORT`, `FRONT_DASH_PORT`). phpMyAdmin n'est joignable que depuis le serveur
(`127.0.0.1:8880`). En production le code est dans l'image (cible `prod`), rien n'est monté :
chaque démarrage reconstruit les images. Détail : [docs/prod.md](docs/prod.md).
Hors terminal, les réponses se lisent dans `ANSWER_TRAEFIK_MODE`, `ANSWER_DOMAIN` et
`ANSWER_ACME_EMAIL`.


## Ça ne démarre pas

```bash
uv run python Learnagement.py doctor
```
La commande ne change rien. Elle contrôle uv, podman ou docker et sa compose, la mémoire, le
disque, les ports (et qui les tient), le `.env` (absent, incomplet, périmé), les conteneurs en
échec avec leurs dernières lignes de journal, et l'âge des secrets. Chaque problème est suivi de
la commande qui le règle ; le code de sortie est 1 s'il y en a un bloquant. Aucun secret n'est
affiché, et les journaux sont masqués (secrets, mails, adresses IP) : relisez-les quand même
avant de les partager. Elle marche quand le moteur est arrêté, et avec un `python3` 3.11 ou plus
quand rien d'autre n'est installé (`python3 Learnagement.py doctor`). Essayée sous Linux ; sous
Windows et macOS, seulement par simulation dans les tests.

## Changer tous les secrets

Après une fuite, instance arrêtée :
```bash
uv run python Learnagement.py stop
uv run python Learnagement.py rotate-secrets
```
La commande liste ce qu'elle va changer, demande `oui`, sauvegarde l'ancien `.env`, puis change
chaque mot de passe là où il vit (base, GlitchTip, Keycloak, dépôt des sauvegardes) avant le
`.env`. Une étape ratée revient à l'état d'avant. Toutes les personnes connectées sont
déconnectées. Détail et ce qui reste à la main :
[docs/prod.md](docs/prod.md#changer-tous-les-secrets).

## Utilisation

Lors du 1e lancement il vous sera demandé si vous souhaitez charger des données. Hors production,
le lanceur propose un jeu fictif (`small`, `medium` ou `large`) : des promos, étudiants,
enseignants, stages, vœux de mobilité, séances et absences inventés, posés sur les maquettes
publiques de Polytech Annecy-Chambéry. Aucune personne réelle, tous les mails en `@example.org`.
Le même jeu se régénère à tout moment, identique pour une même graine :
```bash
python Learnagement.py fake-data --size medium --seed 2026
```
Il est écrit dans `database/data/`, que MySQL ne lit qu'à sa première initialisation.

Comptes de test du jeu fictif, tous avec le mot de passe `learnagement-fictif` ; le login est
le mail, comme pour tout compte interne :

| Identifiant | Profil | Rôle |
|---|---|---|
| `etudiant.demo@example.org` | étudiant | IDU 4e année |
| `enseignant.demo@example.org` | enseignant | sans rôle |
| `entreprises.demo@example.org` | enseignant | Relation entreprises |
| `etudes.demo@example.org` | administratif | Responsable études |
| `international.demo@example.org` | administratif | Relations internationales |
| `scolarite.demo@example.org` | administratif | Responsable de la scolarité |

Si vous avez chargé le jeu de données libres "small", vous trouverez via PhPMyAdmin un ensemble d'utilisateurs de test dont :
- un enseignant : AMELIE.CODRON@truc.com / toto
- un étudiant : LAURENT.BONNIFAIT@machin.com / toto
- un administratif : pierre.tartampion@truc.com / toto

Pour tous les utilisateurs - administratif, enseignant ou étudiant - qui ont un mot de passe, ce dernier est ```toto```.

Si vous n'avez pas chargé de données de test, vous devrez saisir ou importer vos propres données

**Multi-instances** :

Si vous souhaitez lancer plusieurs instances de Learnagement sur la même machine :
- Re-cloner le dépot GIT
- Re-faire la procédure de lancement initiale en changeant le nom et le numéro d'instance

Actuellement 4 instances en parallèle sont possibles.

## Changements d'interface

- **2026-12-22** : limites de connexion partagées entre les processus de l'API
  (`learnagement#T-101`).
  - Les échecs de mot de passe et la limite de débit des routes publiques sont comptés dans la
    table `LNM_throttle_counter` (`V0.5.12`), plus en mémoire : mêmes seuils quel que soit le
    nombre de processus (`API_WORKERS`) ou de réplicas. Aucun service ni variable de plus.
  - Si la table ne répond pas, chaque processus compte en mémoire et le journal porte
    `auth.throttle_store_unavailable` ; la connexion n'est pas refusée pour autant.
- **2026-12-22** : trois pages légales, ouvertes sans connexion (`learnagement#T-186`) :
  `/mentions-legales`, `/confidentialite`, `/accessibilite`. Nouvelles variables, vides par défaut :
  `LEGAL_PUBLISHER`, `LEGAL_PUBLICATION_DIRECTOR`, `LEGAL_HOSTING_PROVIDER`, `LEGAL_CONTACT`,
  `LEGAL_DPO_CONTACT`. À remplir dans le `.env` de la production, sinon la page affiche « À compléter
  par l'établissement » : [docs/legal](docs/legal/README.md).

- **2026-12-22** : deux étudiants peuvent faire le même stage, et une carte les montre
  (`learnagement#T-111`, `learnagement#T-115`, migration `V0.5.8`).
  - `LNM_stage` est unique sur (`id_etudiant`, `date_debut`), plus sur (`entreprise`,
    `intitule`) ; `intitule` va jusqu'à 255 caractères. `POST /etudiants/{id}/stage` rend `409`
    si l'étudiant a déjà un stage qui commence ce jour-là (avant : `500` sur le même intitulé), et
    enregistre `pays`.
  - Nouvelle route `GET /etudiants/stages/locations` : le nombre de stages par ville et par promo,
    sans étudiant. Responsables des études et des stages : toutes les filières ; enseignant : celles
    de ses responsabilités « stage » ; les autres : `403`.
  - Nouvelle page « Carte des stages » des tableaux de bord (administratif et enseignant) et
    nouvelle table `LNM_city` (coordonnées du centre des villes), vide hors du jeu fictif.
  - Avant de mettre à jour une instance qui a des stages : [docs/prod.md](docs/prod.md),
    « Stages et carte ».
- **2026-12-22** : absent ou dispensé n'est plus un zéro (`learnagement#T-207`), et les moyennes
  prennent des coefficients (`learnagement#T-124`), migration `V0.5.7`.
  - `ETU_classical_evaluation` gagne `assessment_status` (`graded`, `excused_absence`,
    `unexcused_absence`, `exempted`) ; `evaluation` peut être nul. La base exige une note si et
    seulement si l'état est `graded`. Les notes existantes sont toutes `graded`, inchangées. Une
    insertion SQL doit nommer ses colonnes.
  - `GET /evaluations/classical/etudiants/{id}` et `…/enseignants/{id}` rendent
    `assessment_status`, avec `evaluation` à `null` hors `graded`. `…/modules/{id}` ne rend que les
    évaluations notées.
  - `…/modules/{id}/average` ne compte que les évaluations notées (un étudiant sans note n'y est
    plus) et rend `is_weighted` : pondérée si chaque évaluation notée du module a son coefficient,
    simple sinon.
  - Nouvelles routes : `…/etudiants/{id}/averages` (par module et par UE),
    `…/enseignants/{id}/averages`, `…/enseignants/{id}/assessments`,
    `PATCH /modules/{id}/assessments/coefficient` (responsable du module ou des études),
    `GET /learning-units/module-coefficients` et
    `PATCH /modules/{id}/learning-units/{id_learning_unit}/coefficient` (administratif ou
    responsable des études). Un coefficient est strictement positif ; `null` le retire.
- **2026-12-22** : la comparaison des maquettes ne dépend plus d'une année (`learnagement#T-198`).
  - Le dossier `app/importers/scripts/matching_26_27/` et ses scripts (dont les deux pages Dash,
    ports 8051 et 8052) sont remplacés par la commande `learnagement-scraping matching --year
    2026-2027 --module …` ([app/importers](app/importers/README.md)) : JSON ou CSV, et les
    graphiques en images avec `--images`.
- **2026-12-22** : l'emploi du temps d'ADE arrive dans la base (`learnagement#T-110`, migration
  `V0.5.6`).
  - Nouvelles routes, réservées aux administratifs : `POST /import/ade/sessions` (l'instantané
    d'un agenda) et `GET /import/ade/unrecognized` (ce qui n'a pas été reconnu).
  - Nouvelles commandes du lanceur `export-teacher-data ID [--output FICHIER]` et
    `erase-teacher-data ID` : accès et effacement demandés par un enseignant sur ces séances
    ([conservation.md](docs/legal/conservation.md)).
  - Nouvelle commande `learnagement-scraping ade-import`
    ([app/importers](app/importers/README.md)) ; elle se lance à la main après `ical-sync`.
  - `EXT_seance_planned`, qu'aucun code n'utilisait, change de colonnes : `duree_h` et
    `id_enseignant` disparaissent, `end_date` et `ical_uid` arrivent. Si une ligne y a été ajoutée
    à la main, la migration s'arrête ([docs/prod.md](docs/prod.md), « Séances prévues »).
  - Une heure iCal sans fuseau est lue à l'heure de Paris (avant : UTC).
- **2026-12-22** : deux commandes du lanceur, `doctor` et `rotate-secrets`
  (`learnagement#T-116`, `learnagement#T-182`). Le `.env` reçoit `SECRETS_ROTATED_AT`, la date
  des secrets.
- **2026-12-22** : un étudiant sans place en mobilité le lit sur la carte (`learnagement#T-138`).
  `GET /university/etudiant/{id}/campaign-status` rend aussi `is_unassigned` : vrai quand la
  saisie est close, qu'une affectation lancée depuis a réussi et que l'étudiant, qui a soumis des
  vœux, n'en a reçu aucune place. Lancer l'affectation sans avoir clôturé l'étape 1 ne le dit à
  personne.
- **2026-12-22** : le quota de mobilité d'un étudiant n'est plus lisible par tous
  (`learnagement#T-206`). `GET /university/etudiant/{id}/quota` est réservé à l'étudiant lui-même
  et aux relations internationales : tout autre compte connecté reçoit `403`.
- **2026-12-21** : une note peut être décimale (`learnagement#T-109`, migration `V0.5.5`).
  - `ETU_classical_evaluation.evaluation` passe à `DECIMAL(4,2)`, de 0 à 20. Les routes
    `/evaluations/classical/…` rendent un nombre qui peut avoir des décimales ; la route
    enseignant rendait un entier.
  - Une seule note par étudiant, module, type et date : en ajouter une seconde est refusé, une
    correction met la ligne à jour (`INSERT … ON DUPLICATE KEY UPDATE`).
  - Avant de mettre à jour une instance qui a des notes : [docs/prod.md](docs/prod.md),
    « Notes décimales ».
- **2026-12-21** : l'année scolaire des quotas de mobilité n'est plus supposée
  (`learnagement#T-200`).
  - `POST /university/admin/assignment/run` exige `annee_scolaire` (avant : `2025-2026` par
    défaut). Les routes des quotas la refusent mal formée : `422`, le format attendu est
    `2026-2027`, deux années consécutives.
  - Nouvelle route `GET /university/school-year` : l'année en cours à Paris, elle commence le
    1er septembre. La page d'administration et la carte des étudiants la lisent.
  - La page enregistrait les quotas sous `2025-2026` quelle que soit l'année : après la mise à
    jour, les vérifier et les ressaisir avant de lancer l'affectation.
- **2026-12-21** : la saisie des vœux de mobilité se ferme vraiment (`learnagement#T-112`,
  migration `V0.5.4`).
  - « Clôturer l'étape 1 » (`POST /university/admin/wishes/force-submit`) clôt la saisie pour tous
    les étudiants : ajouter, déplacer, supprimer ou soumettre un vœu reçoit ensuite `409`. Annuler
    une soumission (`reset-wishes`) reçoit aussi `409`. Lancer une campagne rouvre la saisie.
  - `GET /university/etudiant/{id}/campaign-status` rend aussi `is_closed` ; `is_open` vaut `false`
    une fois la saisie close.
  - Si l'étape 1 avait été clôturée avant cette mise à jour, la clôturer une nouvelle fois.
- **2026-12-21** : l'avancement de l'affectation de mobilité est gardé en base
  (`learnagement#T-102`, migration `V0.5.3`).
  - `GET /university/admin/assignment/status` est réservé aux relations internationales (`403`
    sinon). Il garde `is_running`, `progress`, `step` et `error`, et rend aussi `state`,
    `error_code`, `run_id`, `requested_by`, `started_at`, `finished_at`, `parameters`,
    `eligible_count` et `assigned_count`. `error` est une phrase fixe, sans détail technique.
  - Un second lancement pendant un calcul reçoit `409` (avant : `400`). Un calcul dont le processus
    est mort est abandonné au bout d'une minute sans signe de vie.
- **2026-12-21** : la page d'activation d'un compte existe sur le site PHP, donc en production
  (`learnagement#T-104`) : `/activateAccount?token=<jeton>`, la même adresse que sur le front
  Next. Le jeton quitte l'adresse à l'ouverture et n'entre pas dans le journal d'Apache. L'API ne
  renvoie que le jeton : l'administratif compose le lien avec l'adresse du site.
- **2026-12-21** : la page `/init_password.php`, qui ne répondait plus, est retirée
  (`learnagement#T-105`). Une page PHP qui échoue affiche « Une erreur inattendue est survenue » et
  écrit la cause (sans son message) au journal du conteneur web (`learnagement#T-100`).

- **2026-12-21** : l'agenda personnel de l'accueil est lu par l'API (`learnagement#T-99`). Le
  navigateur envoyait le lien iCal de chacun à un relais tiers, `corsproxy.io`.
  - Nouvelle route `GET /user/{id}/calendars/events` : les séances, en heures UTC.
  - Nouvelle variable `CALENDAR_ALLOWED_HOSTS` (`ade-usmb-ro.grenet.fr` par défaut) : les hôtes,
    séparés par des virgules, d'où l'API accepte un agenda. `POST` et `PATCH` sur
    `/user/{id}/calendars` refusent les autres liens avec un `422`.
- **2026-12-11** : préparation de la migration PostgreSQL 17 à l'identique (`learnagement#T-39`).
  - Nouvelle variable optionnelle `DB_ENGINE` (`mysql` par défaut ; `postgres` pour basculer sur
    `deploy/compose/data_postgres.yml`, image `postgres:17-alpine` épinglée par digest).
  - Variables PostgreSQL déclarées dans `deploy/env.manifest.toml` : `POSTGRES_SERVER`,
    `POSTGRES_PORT` (`5432`), `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
    `POSTGRES_API_USER`, `POSTGRES_API_PASSWORD`.
  - Migrations Flyway PostgreSQL dans `database/migrations-postgres/`, configuration `pgloader`
    (`database/tools/mysql_to_postgres.load`), contrôle d'intégrité
    (`database/tools/verify_pg_migration.py`) et procédure sur copie dans
    [docs/postgres-migration.md](docs/postgres-migration.md).
  - Comparaisons de login insensibles à la casse (`LOWER(login)`) dans l'API et requêtes
    `information_schema` adaptées (`current_schema()`) dans le lanceur.
- **2026-12-12** : la migration `V0.5.0`, reprise de `upstream/dev` (`learnagement#T-93`), renomme
  des tables et colonnes pour PostgreSQL : `MOB_wishes` → `MOB_wish`, `MOB_filiere_quotas` →
  `MOB_filiere_quota`, `id_quota` → `id_filiere_quota`, `intitulé` → `intitule`. Les réponses de
  l'API sur les stages portent donc `intitule` au lieu de `intitulé`. Flyway l'applique au
  lancement : la base doit passer en `V0.5.0` en même temps que le code. Les sessions MySQL de
  l'API tournent en `ANSI_QUOTES`.
- **2026-12-11** : les migrations SQL sont désormais appliquées par **Flyway** (`learnagement#T-88`).
  - Nouveau service `flyway_<instance>` (`flyway/flyway:11-alpine` épinglé par digest dans
    `deploy/compose/flyway.yml`) exécuté avant `backend_python_<instance>` ; `Learnagement.py start`
    s'arrête si Flyway échoue (doublon de version, somme de contrôle modifiée, erreur SQL).
  - Les doublons `V0.2.0__*` ont été renumérotés (`V0.2.0__add_loggin4ldap.sql`,
    `V0.2.1__calendar_init.sql`, `V0.2.2__update_mobility.sql`) et `V0.99.0__trigger_init.sql`
    est devenu la migration répétable `R__trigger_init.sql`.
  - Une base existante sans table `flyway_schema_history` reçoit automatiquement une `baseline` à
    sa dernière version appliquée avant `migrate`.
  - `deploy/backup/backup.sh restore` et `launcher/db.py` (`backup` / `restore`) conservent et
    rechargent `flyway_schema_history`.
- **2026-12-11** : service IA (`learnagement#T-64`).
  - Nouvel environnement `--env ia` du lanceur (`ollama`, `ollama_init`, `qdrant`, `ai_service` sur
    `127.0.0.1:${AI_SERVICE_PORT}` uniquement ; option GPU NVIDIA `OLLAMA_GPU=true`). Ni `dev` ni
    `prod` ne lancent ces conteneurs.
  - Documentation : [docs/assistant.md](docs/assistant.md).
- **2026-12-11** : révocation des jetons JWT à la déconnexion (`learnagement#T-68`).
  - `POST /logout` renvoie désormais `{"message": "Logged out"}` (au lieu de
    `{"message": "Logout page in construction"}`) et inscrit le `jti` du jeton dans
    `LNM_revoked_token` (`V0.4.5__revoked_tokens.sql`) jusqu'à son expiration ; tout appel
    ultérieur avec ce jeton reçoit `401`.
- **2026-12-10** : jeton de service en lecture seule pour les projets externes (`learnagement#T-42`).
  - Nouvelle variable d'environnement optionnelle de l'API : `READONLY_SERVICE_TOKEN`
    (désactivée si absente ou vide). Transmise en `Authorization: Bearer <jeton>`, elle donne
    un accès en lecture seule (`GET` uniquement) aux routes de maquettes et de modules
    (`domains/maquette_module/`, marquées `ServiceTokenBearer` dans `app/api/openapi.json`).
  - Toute autre route (étudiants, enseignants, mobilité, administration…) ou méthode d'écriture
    (`POST`, `PATCH`, `PUT`, `DELETE`) renvoie `403` ; un jeton absent ou invalide renvoie `401`.
  - Décision documentée dans [docs/adr/0005-acces-externe-jeton-service.md](docs/adr/0005-acces-externe-jeton-service.md).
- **2026-12-10** : `GET /etudiants` (annuaire minimal, `learnagement#T-72`).
  - Champs retirés de `GET /etudiants` : `id_etudiant` et `ExplicitSecondaryK` ; la route ne renvoie
    plus que les cinq champs de l'annuaire (`nom`, `prenom`, `formation`, `promo`, `mail`).
  - La fiche complète (`GET /etudiants/{id_etudiant}`) est réservée à l'étudiant concerné, au
    responsable des études et à l'enseignant responsable sur son périmètre (`403` sinon).
- **2026-12-21** : suivi de production (`learnagement#T-70`).
  - Le conteneur `glitchtip_worker` disparaît (GlitchTip 7 n'a plus de processus dédié) : après la
    mise à jour, `podman rm -f learnagement_glitchtip_worker_<instance>` s'il reste.
  - Nouvelle variable `BACKUP_HEARTBEAT_URL` (battement d'une sauvegarde saine).
- **2026-12-10** : suivi de production GlitchTip (`learnagement#T-70`).
  - Nouvel environnement `--env monitoring` (dev + GlitchTip) et ajout de GlitchTip (`glitchtip`,
    `glitchtip_postgres`, `glitchtip_valkey`) en `prod`.
  - Nouvelles variables dans `deploy/env.skeleton` : `MONITORING_DSN` (vide = désactivé),
    `MONITORING_TRACES_RATE` (`0.1`), `MONITORING_SLOW_MS` (`2000`), `MONITORING_ALERT_EMAILS`,
    `MONITORING_WEBHOOK_URL`, `GLITCHTIP_PORT`, `GLITCHTIP_DOMAIN`, `GLITCHTIP_EMAIL_URL`,
    `GLITCHTIP_DEFAULT_FROM_EMAIL`, `GLITCHTIP_ENABLE_OPEN_USER_REGISTRATION`.
  - Route `GET /api/health` ajoutée à l'API (en complément de `GET /health`). Détail :
    [docs/prod.md](docs/prod.md).
- **2026-12-10** : sauvegardes incrémentales et chiffrées (`restic`, learnagement#T-44).
  - `deploy/backup/backup.sh` utilise `restic` (`BACKUP_REPOSITORY`, défaut `BACKUP_DIRECTORY`, et
    `BACKUP_PASSWORD` généré par le lanceur). Rétention : 7 quotidiennes, 4 hebdomadaires,
    12 mensuelles ; `restic check` hebdomadaire.
  - Les anciennes variables `BACKUP_OFFSITE`, `BACKUP_OFFSITE_DIRECTORY` et `BACKUP_RETENTION_DAYS`
    sont dépréciées : elles restent lues une version encore avec un avertissement dans les journaux,
    puis seront retirées.
- **2026-12-10** : l'API n'exécute plus de DDL au démarrage et utilise un compte MySQL dédié.
  - Nouvelles variables : `MYSQL_API_USER_LOGIN` (`learnagement_api` par défaut dans
    `deploy/env.skeleton`) et `MYSQL_API_USER_PASSWORD` (mot de passe généré automatiquement).
  - L'API (`app/api/db/connection.py`) se connecte désormais avec ce compte, limité à `SELECT`,
    `INSERT`, `UPDATE`, `DELETE` et `EXECUTE` sur la base ; `MYSQL_USER_LOGIN` garde tous les droits
    pour le lanceur, les sauvegardes et les migrations.
  - Les vues `ExplicitSecondaryKs_*` ne sont plus créées par `app/api/app.py` au démarrage de
    l'API, mais par le lanceur (`launcher/secondary_keys.py`) au `start` ; leurs avertissements
    (`init.table_without_secondary_key`, `init.primary_key_misnamed`) partent avec lui.
  - Pour une instance existante : au prochain `python Learnagement.py start`, le lanceur ajoute
    `MYSQL_API_USER_LOGIN` et `MYSQL_API_USER_PASSWORD` dans `.env`, crée ou met à jour le compte
    MySQL restreint, puis rafraîchit les vues `ExplicitSecondaryKs_*`, sans coupure d'accès.
- **2026-12-10** : phpMyAdmin et Dash en production.
  - phpMyAdmin redémarre en production, mais son port n'est publié que sur `127.0.0.1`, sans
    route Traefik, dans les trois modes : sur le serveur, ou depuis un poste par un tunnel SSH
    (`ssh -L 8880:127.0.0.1:8880 <serveur>`, puis `http://localhost:8880`). `PMA_BASICAUTH`,
    `ANSWER_PMA_USER` et `ANSWER_PMA_PASSWORD` ne sont plus lues.
  - En mode `domain`, Dash passe de `dash.<domaine>` à `www.<domaine>/dash/`, pour recevoir le
    cookie de connexion ; `FRONT_DASH_URL` d'une instance existante est mise à jour au démarrage,
    et `FRONT_DASH_SUBDOMAIN` ne sert plus dans ce mode.
  - Pages APC : `APC_ASSISTANT_ENABLED` (`false` en production, `true` en développement) coupe
    l'assistant IA et ses appels Groq tout en laissant les onglets de données en préversion ;
    `GROQ_API_KEY` est déclarée vide dans `deploy/env.skeleton` et absente de `deploy/env.prod`.
- **2026-12-09** : reprise de `dev` (Flavien, `44441b77`), avec ses noms.
  - Variable `INTERNAL_PROXY_SECRET` (et non plus `PROXY_SHARED_SECRET`), générée au démarrage si
    elle manque ; `TRUSTED_PROXIES` n'est plus lue. Le front PHP l'envoie à l'API dans
    `X-Internal-Token` avec l'adresse du client dans `X-Client-IP` ; l'API ne croit cette adresse
    qu'avec le secret et si c'est une IP valide, sinon elle compte celle de la connexion. Le PHP
    lit `TRUSTED_PROXY_IPS` (adresses ou CIDR de Traefik) : `X-Forwarded-For` n'est cru que d'elles.
  - Limite de débit : `60/minute` sur `/token`. Échecs de connexion : 5 gratuits par compte et
    adresse, 30 par adresse, puis un verrouillage de 30 s doublé à chaque échec jusqu'à 15 min
    (429, `Retry-After`) ; un compte attaqué de partout est signalé dans le journal, jamais bloqué.
    En mémoire à l'époque ; en base depuis le 2026-12-22.
  - Routes ajoutées : `GET /etudiants/stage_assignable`, `POST /admin/etudiants/` et
    `POST /admin/etudiants/import` (rôle « Administrator Administrator », 409 si le mail est déjà
    pris par un enseignant ou un administratif), `GET /filieres/{nom_filiere}/maquette`,
    `GET /filieres/dags/graph`. `GET /filieres/dags` rend aussi `libelle_composante_essentielle`.
  - Créer, modifier ou retirer un stage (`POST /etudiants/{id}/stage`, `PATCH`, `DELETE`) demande
    `responsable_etudes` ou une responsabilité « stage » qui couvre la filière et l'année de
    l'étudiant ; `responsable_stages` seul n'y suffit plus.
  - L'API n'a plus de CORS ; ses journaux ne portent plus les paramètres SQL ni les rôles.
  - `INSTANCE_URL`, `FRONT_PHP_URL` et `FRONT_DASH_URL` portent leur protocole ;
    `FRONT_PHP_PROTOCOL` n'est plus lu par le web. Nouvelles variables : `TRAEFIK_MODE`, `DOMAIN`,
    `ACME_EMAIL`, `ACME_STAGING`, `TRAEFIK_API_PORT` (tableau de bord sur 127.0.0.1 seulement).
  - Options du démarrage : `--docker-options` et `--from-scratch` ; les anciennes formes
    (`--docker_option`, `--docker_options`, `--from_scratch`) restent acceptées.
  - Les tableaux de bord refusent de démarrer sans `JWT_SIGNING_KEY` de 32 caractères au moins ;
    un jeton sans expiration est refusé ; le jeton vient du cookie `lnm_token`, jamais de l'URL.
- **2026-12-10** : conservation et anonymisation RGPD des données personnelles (`learnagement#T-73`).
  Nouvelle variable `DATA_RETENTION_DAYS=365` dans `deploy/env.skeleton` (et durée des sauvegardes
  plafonnée à `DATA_RETENTION_DAYS + 31` jours dans `deploy/backup/backup.sh`). Migration
  `V0.4.6__student_retention.sql` (`date_fin_scolarite`, `anonymized_at` sur `LNM_etudiant`).
  Nouvelles commandes du lanceur :
  `python Learnagement.py purge-personal-data [--dry-run] [--student-id ID]` et
  `python Learnagement.py export-personal-data ID [--output FICHIER]`. Détails et politique à
  valider par le DPO : [docs/legal/conservation.md](docs/legal/conservation.md).
- **2026-11-18** : nouvelle commande du lanceur, `fake-data`, et nouvelle question au premier
  lancement hors production : un jeu fictif (`small` par défaut) ou vos propres fichiers
  (`none`, l'ancien comportement). La production ne change pas.
- **2026-11-18** : la base refuse (erreur SQL 45000) une personne dont le login ou le mail existe
  déjà dans une autre des tables `LNM_administratif`, `LNM_enseignant`, `LNM_etudiant`
  (migration `V0.4.3`). Avant de l'appliquer, `database/tools/people_in_several_tables.sql` liste les
  doublons déjà présents, à régler à la main.
- **2026-11-18** : nouvelle commande `python Learnagement.py structuredb [--output FICHIER]` :
  la structure de la base sans ses données (tables avec leurs commentaires, vues, routines,
  triggers), par défaut dans `database/backup/structure.sql`.
- **2026-11-18** : un compte interne s'active par lien, plus en envoyant un hash à l'admin.
  `POST /account-activation` (`{"login"}`, administratif seulement) renvoie un jeton à usage
  unique valable 7 jours ; la personne ouvre `/activateAccount?token=<jeton>` sur le site,
  qui envoie le mot de passe à `POST /account-activation/confirm` (`{"token", "password"}`, 12
  caractères au moins, 72 octets au plus, une lettre accentuée en comptant deux) : l'API le hache. Migration `V0.4.2__account_activation.sql`.
- **2026-11-18** : phpMyAdmin ne démarre plus en production (`start --env prod`) : la base contient
  des données personnelles et son port était joignable depuis tout le VPN. Il reste en dev. Pour
  consulter la base de prod : `docker exec -it learnagement_data_mysql_<instance> mysql …` sur le
  serveur, ou une sauvegarde (`backupdb`).
- **2026-11-17** : `POST /modules/create` est retiré au profit de `POST /modules`. L'ancienne route
  écrivait dans des colonnes absentes de `MAQUETTE_module` (`nom_module`, `hProj`, `hPerso`) et
  échouait toujours. La nouvelle prend `code_module`, `nom`, `hCM`, `hTD`, `hTP`, `hProj`,
  `hPerso`, `ECTS`, `semestre`, `id_responsable`, `id_discipline`, réservée au responsable des
  études (409 si le code existe déjà). Nouvelle route : `GET /enseignants/{id}/rendus`, les
  rendus à venir d'un enseignant.

## Arrêt de l'app

L'app s'arrête, sans perte de donnée, via la commande :  
```bash
python Learnagement.py stop
```

## Stop or Clean up from scratch the app


To destroy, remove all data to restart from scratch:  
```bash
python Learnagement.py stop
python Learnagement.py start --from_scratch
```

## Sauvegardes

En production, la base est sauvegardée chaque jour dans `database/backup/` par le conteneur
`data_mysql_backup` ; la vérification et la restauration sont décrites dans
[docs/prod.md](docs/prod.md#sauvegardes).

## Kubernetes

Socle préliminaire : **rien n'est déployé** (images en placeholders, aucun cluster). Manifestes
Kustomize dans `deploy/kubernetes/base/`, `Containerfile` des quatre images dans
`deploy/kubernetes/images/`, documentation dans [docs/kubernetes/](docs/kubernetes/README.md).
```bash
uv run --project deploy/kubernetes python deploy/kubernetes/validate_base.py   # demande kubectl
uv run --project tests/integration pytest tests/integration   # contrats entre services, sans base
```
Le workflow `.github/workflows/kubernetes-images.yml` ne part qu'à la main : il construit et teste
les images avec podman, ne publie rien.

## Major upgrade

- step 1: back-up your DB
```bash
python Learnagement.py backupdb
```
- step 3: stop the current instance
```bash
python Learnagement.py stop
```
- step 4: deactivate your python environment
- step 4: move out of your Learnagement directory, get a new clone of Learnagement git, create, activate a new python environment and install requirements
- step 5: move into the new repository and switch to the required branch
- step 6: create "./db/data/" directory and copy your backed-up data into
```bash
mkdir ./db/data/
cp /[INITIAL PATH TO LEARNAGEMENT]/db/backup/VX.X.X__data_XXX[CURENT DATE].sql ./db/data/
```
- step 7: start the new instance (it will start like 1st time, so given the same port to the old instance to keep the service continuity)
```bash
python Learnagement.py start
```

[Doc](docs/README.md) - [Contribuer](CONTRIBUTING.md) - [Backlog](docs/backlog/README.md) - [CRediT](./CREDITS.md) - [Licence](./LICENSE)
