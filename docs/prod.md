# La production

Pour installer, mettre à jour, restaurer ou réagir à une panne, pas à pas :
[le carnet d'exploitation](runbook.md). Cette page est le détail de chaque réglage.

## Traefik, le point d'entrée

En production (`--env prod`), Traefik reçoit tout le trafic ; les fronts ne publient plus leur
port eux-mêmes. Deux conteneurs s'ajoutent à l'instance, définis dans `deploy/compose/` :

- `socket_proxy` (Tecnativa) : le seul à monter le socket du moteur, en lecture des conteneurs
  (`CONTAINERS=1`, `POST=0`), sur un réseau interne ;
- `reverse_proxy_traefik` : lit les conteneurs par ce proxy, les routes sont dans les labels de
  chaque application. Son tableau de bord (`TRAEFIK_API_PORT`, 8080) n'est publié que sur
  `127.0.0.1`. Son adresse sur le réseau des fronts est fixe (`TRAEFIK_FRONT_IP`, dans la moitié
  basse de `FRONT_SUBNET`) : le web ne croit l'adresse du client (`X-Client-IP`) que de cette
  adresse (`TRUSTED_PROXY_IPS`), et ne parle à l'API qu'avec `INTERNAL_PROXY_SECRET`
  (`X-Internal-Token`), généré par le lanceur et ajouté au démarrage à un `.env` qui ne l'a pas.

Au premier démarrage en production, le lanceur demande le mode (`TRAEFIK_MODE`) :

| Mode | Adresse | Certificat |
|---|---|---|
| `local` (défaut) | `https://www.<hôte>`, `https://dash.<hôte>`, ou `https://<hôte>:<port>` (`FRONT_PHP_PORT`, `FRONT_DASH_PORT`) | une autorité locale (`deploy/certs/traefik/ca.pem`), à installer une fois sur chaque poste client |
| `domain` | `https://www.<DOMAIN>`, Dash sous `https://www.<DOMAIN>/dash/` | Let's Encrypt (`ACME_EMAIL`) ; `ACME_STAGING=true` tant que le domaine n'est pas essayé |
| `none` (dev) | le port de chaque front | aucun |

`INSTANCE_URL`, `FRONT_PHP_URL` et `FRONT_DASH_URL` portent leur protocole (`https://…`) : ce sont
les adresses publiques que lisent le web et Dash. Le certificat du mode local couvre `DOMAIN`,
`INSTANCE_HOST`, leurs sous-domaines et l'adresse IP ; il est refait quand ces noms changent.

**phpMyAdmin** tourne en production, mais ne publie son port que sur `127.0.0.1`, sans route
Traefik : sur le serveur, ou depuis un poste par un tunnel SSH
(`ssh -L 8880:127.0.0.1:8880 <serveur>`, puis `http://localhost:8880`).

**Le moteur.** docker ou podman (`DOCKER_COMMAND`). Le socket vient de son chemin réel :
`podman info` pour podman (le service se démarre par `systemctl --user enable --now
podman.socket`, le lanceur le rappelle s'il manque), `DOCKER_HOST` ou `/var/run/docker.sock` pour
docker.

**Les images.** Les cibles `dev` et `prod` de chaque `Containerfile` : en production, le code et
ses dépendances sont dans l'image, rien n'est monté, et le démarrage reconstruit l'image sans
relancer `uv sync`, `composer install` ni `pytest` (`entrypoint.sh`). Le `.env` n'y entre jamais
(`.containerignore`, doublé de `Containerfile.dockerignore` pour docker). La CI construit les
trois images de production (`images` dans `.github/workflows/ci.yml`).

**Limites mémoire et processeur.** Chaque fragment compose (`deploy/compose/*.yml` et
`app/*/compose.yaml`) borne ses ressources via `deploy.resources.limits` (`memory` et `cpus`,
alignés sur `deploy/kubernetes/base/`). Pour mesurer la consommation réelle sur le serveur :

```bash
python -m launcher.perf     # enveloppe podman/docker stats --no-stream
```

**Ce qui n'est pas vérifié.** Les trois modes ont été essayés sur des instances jetables
(connexion, passage à Dash, déconnexion), `domain` sans Let's Encrypt, sur des ports hauts, jamais
sur une machine de production ; le premier démarrage d'un vrai domaine est à surveiller
(`docker logs learnagement_reverse_proxy_traefik_<instance>`).

## Sauvegardes

En production, le conteneur `learnagement_data_mysql_backup_<instance>` sauvegarde la base
chaque jour à `BACKUP_AT` (02:00 par défaut, heure de Paris), avec `deploy/backup/backup.sh` et
`restic` :

- `mysqldump --single-transaction` est envoyé directement dans `restic backup --stdin` : chaque
  sauvegarde est **dédupliquée** (seuls les blocs modifiés sont envoyés), **chiffrée** avant de
  quitter le conteneur et **étiquetée** avec la dernière version Flyway réussie
  (`--tag schema:<version>` lue dans `flyway_schema_history`, ou `schema:unknown` si absente,
  plus `--tag learnagement`) ;
- rétention par `restic forget --prune` : **7 quotidiennes, 4 hebdomadaires, 12 mensuelles** (rien
  au-delà d'un an) ;
- vérification hebdomadaire automatique par `restic check` (un échec compte comme une sauvegarde
  ratée) ;
- une première sauvegarde est faite dès le premier démarrage du conteneur.

Les variables sont dans `deploy/env.skeleton` (`BACKUP`, `BACKUP_AT`, `BACKUP_DIRECTORY`,
`BACKUP_REPOSITORY`, `BACKUP_PASSWORD`, `BACKUP_MAX_AGE_HOURS`, `BACKUP_ALERT_URL`,
`BACKUP_HEARTBEAT_URL`).
`BACKUP_PASSWORD` est généré automatiquement par le lanceur (et ajouté au `.env` d'une instance
existante au démarrage) : ne jamais le perdre ni l'afficher dans les journaux.

**Savoir si elles marchent.** Le conteneur passe `unhealthy` quand la dernière sauvegarde (ou la
vérification hebdomadaire) a échoué ou date de plus de `BACKUP_MAX_AGE_HOURS` heures (26) :

```bash
docker ps --filter name=data_mysql_backup     # healthy / unhealthy
docker logs learnagement_data_mysql_backup_<instance>
```

Si `BACKUP_ALERT_URL` est rempli, chaque échec y est aussi envoyé en POST (champ `message`). Si
`BACKUP_HEARTBEAT_URL` est rempli, la sonde de santé l'appelle tant que la sauvegarde va
(voir « Suivi de production »).

**Une sauvegarde tout de suite** (avant une mise à jour, par exemple) :

```bash
docker exec learnagement_data_mysql_backup_<instance> /bin/bash /opt/backup.sh once
```

### Brancher une destination

Par défaut (`BACKUP_REPOSITORY` vide), le dépôt restic est créé dans `BACKUP_DIRECTORY`
(`../database/backup`, monté sur `/backup`). Pour envoyer les sauvegardes hors du serveur :

1. **Destination gérée par restic** : renseigner `BACKUP_REPOSITORY` dans le `.env` de l'instance :
   - **Répertoire local ou monté** : laisser `BACKUP_REPOSITORY` vide (utilise `BACKUP_DIRECTORY`,
     monté sur `/backup`) ou indiquer un chemin absolu dans le conteneur ;
   - **`sftp:user@serveur:/chemin`** (natif restic, `openssh-clients` inclus dans l'image) :
     remplace `scp` sur le même canal SSH chiffré (`scp:` n'est pas géré directement par restic car
     le dépôt exige listage et lectures aléatoires) ;
   - **`rclone:remote:chemin`**, **`rest:https://...`**, **`s3:...`** : backends distants chiffrés
     (`rclone:` requiert le binaire `rclone` et ses variables `RCLONE_CONFIG_*`).
   - **FTP en clair (`ftp://`, `ftp:`, `rclone::ftp`) écarté et refusé** : le protocole FTP
     transmet identifiant et mot de passe en clair sur le réseau (contraire à la politique
     `[SECRETS]`). Utiliser `sftp:` ou un montage chiffré côté hôte.
2. **Identifiants de la destination** : les poser uniquement dans le `.env` (ex. `AWS_ACCESS_KEY_ID`,
   `AWS_SECRET_ACCESS_KEY`, `RESTIC_REST_USERNAME`, `RESTIC_REST_PASSWORD`, `RCLONE_CONFIG_*`) ;
   le conteneur les lit via `env_file` sans jamais les journaliser (y compris en cas d'échec ou de
   destination injoignable). Pour `sftp:`, monter la clé SSH en lecture seule dans le conteneur ou
   configurer `RESTIC_SFTP_COMMAND` / `~/.ssh`.
3. **Montage côté hôte (`cifs`, `nfs`, `sshfs`)** : si le stockage universitaire est un partage
   réseau, le monter **côté hôte** (ex. sur `/mnt/learnagement-backup` via `/etc/fstab` avec un
   fichier `credentials=` en `0600` pour `cifs`, un export `nfs`, ou `sshfs`), jamais dans le
   sidecar. Mettre ensuite `BACKUP_DIRECTORY=/mnt/learnagement-backup` dans `.env` (et laisser
   `BACKUP_REPOSITORY` vide).
4. Relancer l'instance, puis lancer `backup.sh once` et vérifier les instantanés :

```bash
docker exec learnagement_data_mysql_backup_<instance> bash -c \
  'export RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-/backup}" RESTIC_PASSWORD="$BACKUP_PASSWORD"; restic snapshots'
```

**L'alerte** part en POST, champ `message`, vers `BACKUP_ALERT_URL`. Un webhook entrant
(Mattermost, Slack, Teams via un connecteur) ou un service qui transforme un webhook en mail
convient.

### Changer le mot de passe du dépôt

Pour changer tous les secrets d'un coup : [Changer tous les secrets](#changer-tous-les-secrets).
Pour renouveler `BACKUP_PASSWORD` sans perdre l'historique des sauvegardes :

```bash
docker exec -it learnagement_data_mysql_backup_<instance> bash -c \
  'export RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-/backup}" RESTIC_PASSWORD="$BACKUP_PASSWORD"; restic key passwd'
```

Reporter ensuite le nouveau mot de passe dans `BACKUP_PASSWORD` du `.env` de l'instance et
relancer (`python Learnagement.py start --env prod`).

### Restaurer (y compris une sauvegarde ancienne)

La restauration se fait en `root` : les triggers ne peuvent pas être créés par l'utilisateur
`learnagement` (erreur 1419, `SUPER privilege`). Le mot de passe est lu dans le conteneur, il
n'est pas tapé.

Chaque instantané porte l'étiquette `schema:<version>` (ex. `schema:0.4.6`). Pour recharger une
sauvegarde ancienne sur un code plus récent, la séquence est :
**base vide → Flyway jusqu'à la version du snapshot → chargement du dump → Flyway jusqu'à la
dernière version**.

1. Arrêter ce qui écrit dans la base (`backend`, `web`, `dashboards`), en gardant `data_mysql` et
   `data_mysql_backup`.
2. Lister les instantanés disponibles (`latest` ou un identifiant précis) et vérifier leur version
   de schéma :

```bash
docker exec learnagement_data_mysql_backup_<instance> bash -c \
  'export RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-/backup}" RESTIC_PASSWORD="$BACKUP_PASSWORD"; restic snapshots'
docker exec learnagement_data_mysql_backup_<instance> /bin/bash /opt/backup.sh schema-version latest
```

3. **Commande automatisée** (recommandée : enchaîne base vide, `flyway migrate -target=<version>`,
   chargement du dump en `root`, puis `flyway migrate`) :

```bash
python Learnagement.py restore-backup latest        # ou un identifiant de snapshot (ex. 81c47f6e)
```

4. **Équivalent manuel** (base vide → Flyway cible → dump → Flyway dernière version) :

```bash
MYSQL=learnagement_data_mysql_<instance>
BACKUP=learnagement_data_mysql_backup_<instance>
SNAP=latest
SCHEMA_VERSION=$(docker exec $BACKUP /bin/bash /opt/backup.sh schema-version "$SNAP")

docker exec -i $MYSQL sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -e \
  "DROP DATABASE IF EXISTS $MYSQL_DATABASE; CREATE DATABASE $MYSQL_DATABASE;"'
if [ "$SCHEMA_VERSION" != "unknown" ]; then
  podman compose -f deploy/compose.yaml run --rm --no-deps flyway_<instance> \
    migrate "-target=$SCHEMA_VERSION"
fi
docker exec $BACKUP /bin/bash /opt/backup.sh dump "$SNAP" \
  | docker exec -i $MYSQL sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot "$MYSQL_DATABASE"'
podman compose -f deploy/compose.yaml run --rm --no-deps flyway_<instance> migrate
```

5. Relancer l'application (`python Learnagement.py start`).

Une restauration jamais essayée ne compte pas : la refaire sur une instance de test à chaque
rentrée, et noter ici sa date et sa durée.

| Date | Base | Durée | Vérification |
|---|---|---|---|
| 2026-11-17 | jeu libre `small_set`, 50 tables (55 Ko compressé) | 5 s | sommes de contrôle des 50 tables et 4 triggers identiques |

## Certificats

### auto-signé

Création d'un certificat autosigné.

```bash
# générer le certificat
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -sha256 -days 3650 -nodes
```

```bash
# Renommer pour correspondre à SSL_EXTERNAL_DIR
mv cert.pem  deploy/certs/external/cert.pem
mv key.pem   deploy/certs/external/key.pem
```
Les problèmes classiques du certificat auto-signé :
- le  navigateur ne fait pas confiance à une autorité inconnue ;
- Firefox lève l'erreur `SSL_ERROR_RX_RECORD_TOO_LONG`.

La solution dépend de ton contexte.

---

### En dev local → `mkcert` (recommandé)

`mkcert` crée une autorité de certification locale reconnue par ton navigateur.

```bash
# Installer mkcert
sudo apt install mkcert        # Linux
brew install mkcert            # Mac
choco install mkcert           # Windows

# Installer l'autorité locale dans le navigateur
mkcert -install

# Générer le certificat pour ton domaine local
mkcert localhost 127.0.0.1 monapp.local
# génère localhost+2.pem et localhost+2-key.pem
```

```bash
# Renommer pour correspondre à SSL_EXTERNAL_DIR
mv localhost+2.pem     deploy/certs/external/cert.pem
mv localhost+2-key.pem deploy/certs/external/key.pem
```

✅ Plus d'avertissement dans le navigateur, valable pour toute la machine.

---

### En prod → Let's Encrypt (certificat reconnu officiellement)

```bash
# Via certbot
sudo apt install certbot
sudo certbot certonly --standalone -d mondomaine.com

# Les certs sont générés dans :
# /etc/letsencrypt/live/mondomaine.com/fullchain.pem
# /etc/letsencrypt/live/mondomaine.com/privkey.pem
```

Ou via **Caddy** qui gère Let's Encrypt automatiquement sans rien faire.

## Suivi de production (GlitchTip)

En production (`--env prod`) et dans l'environnement dédié (`--env monitoring`), l'instance lance
**GlitchTip** 7 (auto-hébergé, avec PostgreSQL 17 et Valkey 8) pour suivre les erreurs, les temps
de réponse, la disponibilité des services et le battement des sauvegardes. Un seul conteneur sert
l'interface et dépile les tâches.

- **Où lire le suivi** :
  - mode `domain` : `https://www.<DOMAIN>/suivi`. Poser dans le `.env`
    `GLITCHTIP_DOMAIN=https://www.<DOMAIN>/suivi` (adresse des liens des alertes et du DSN). Le
    port local ne sert alors pas l'interface : passer par `/suivi` ;
  - sinon : `http://127.0.0.1:${GLITCHTIP_PORT}` sur le serveur (8090 en prod, 48090 en
    `monitoring`), ou par tunnel SSH `ssh -L 8090:127.0.0.1:8090 <serveur>`.
- **Premier compte, aussitôt après le premier démarrage** : tant qu'aucun compte n'existe,
  l'inscription est ouverte à qui atteint la page. Créer l'administrateur sur le serveur :

  ```bash
  podman exec -it learnagement_glitchtip_<instance> ./manage.py createsuperuser
  ```

  L'inscription se ferme ensuite (`GLITCHTIP_ENABLE_OPEN_USER_REGISTRATION=false`). Dans
  l'interface, créer l'organisation, une équipe (s'y ajouter : seuls ses membres reçoivent les
  mails) et un projet.
- **Activation des SDK** (`app/api/`, `app/dashboards/`, `app/web/` PHP et JavaScript) : copier le
  DSN du projet dans `MONITORING_DSN` (vide = suivi désactivé, aucun envoi), puis relancer. Sans
  domaine, remplacer son hôte par `glitchtip:8000` (`http://<clé>@glitchtip:8000/<projet>`) : les
  conteneurs n'atteignent pas `127.0.0.1` ; les erreurs du navigateur ne remontent alors pas.
  `send_default_pii=False` et les filtres `before_send` retirent mails, logins, jetons, cookies et
  corps de requête, en ne gardant que `user_id`. Les traces échantillonnent
  `MONITORING_TRACES_RATE` (0.1) avec le gabarit de route (`/etudiants/{id_etudiant}`).
- **Sondes** (*Uptime Monitors*, rattachées au projet, seuil de confirmation `2`) :
  - web et Dash, sondes *GET* sur les adresses publiques : `https://www.<DOMAIN>/health` et
    `https://www.<DOMAIN>/dash/health` ;
  - API, qui n'est pas publiée et dont le certificat interne est auto-signé : sonde *TCP Port* sur
    `learnagement_backend_python_<instance>:4000` (le processus écoute ; `/api/health` n'est pas
    appelée). Une sonde *GET* refuse un nom d'hôte sans point, donc un nom de conteneur.
- **Sauvegarde** : créer un moniteur *Heartbeat* (intervalle 300 s, seuil `2`) et poser son
  adresse dans `BACKUP_HEARTBEAT_URL`, hôte remplacé par `glitchtip:8000` (sans le `/suivi`) :
  `http://glitchtip:8000/api/0/organizations/<org>/heartbeat_check/<uuid>/`. La sonde du conteneur
  de sauvegarde l'appelle toutes les minutes tant que la dernière sauvegarde est réussie et
  récente ; l'alerte tombe environ dix minutes après le dernier appel. `BACKUP_ALERT_URL`, appelée à
  l'échec, ne doit pas viser ce moniteur.
- **Qui reçoit quoi** : les membres de l'équipe du projet, par le SMTP de `GLITCHTIP_EMAIL_URL`
  (ex. `smtp://user:pass@smtp.univ-smb.fr:587/?tls=True`), expéditeur
  `GLITCHTIP_DEFAULT_FROM_EMAIL`. Avec `consolemail://` (défaut), rien ne part : les mails vont au
  journal. Dans le projet, créer une alerte : « 1 erreur en 1 minute » et « sondes » (*uptime*).
  `MONITORING_ALERT_EMAILS`, `MONITORING_WEBHOOK_URL` et `MONITORING_SLOW_MS` ne sont lues par
  aucun code.
- **Pas d'alerte sur la lenteur** : GlitchTip 7 alerte sur un nombre d'erreurs et sur les sondes,
  pas sur le p95 d'une route. Les durées se lisent dans *Performance*.
- **Ajouter un webhook** (Slack, Mattermost, Teams…) : dans l'alerte du projet, ajouter un
  destinataire *webhook* et coller son adresse. Une adresse privée est refusée.
- **Ressources mesurées** (instance jetable, 2026-12-21, au repos) : GlitchTip ~220 Mo,
  PostgreSQL ~60 à 80 Mo, Valkey ~10 Mo, soit ~300 Mo ; limites posées 512, 512 et 128 Mo. Le
  premier démarrage migre la base et demande une à deux minutes.
- **Travailleurs API et télémétrie** : `API_WORKERS` règle le nombre de processus uvicorn de
  l'API derrière Traefik (`2` en production, `1` en développement). Si
  `OTEL_EXPORTER_OTLP_ENDPOINT` est renseigné, l'API émet des traces et métriques OTLP/HTTP
  sans données personnelles (désactivé par défaut lorsqu'il est vide).
- **File de tâches en arrière-plan** : une file de tâches persistée (exports Excel, imports,
  assistant) n'est pas critique en production (Flavien, 2026-12-09) : aucun import direct en
  base n'y est fait et les opérations courantes restent de l'ordre de la seconde.

## Changer tous les secrets

Après une fuite (ou chaque année : `doctor` le rappelle au bout de 365 jours), une seule commande,
sur le serveur, instance arrêtée :

```bash
uv run python Learnagement.py stop
uv run python Learnagement.py rotate-secrets   # liste, demande « oui », puis change
uv run python Learnagement.py start
```

Sans terminal, la réponse se lit dans `ANSWER_ROTATE_SECRETS=oui`.

**Pas encore essayée sur une vraie instance** (`learnagement#T-182`) : la jouer d'abord sur une
instance de test, jamais directement en production.

**Ce qu'elle fait**, dans cet ordre :

1. Démarre les seuls services dont un secret change (base, sauvegarde, Keycloak, base de
   GlitchTip), et vérifie que chaque secret actuel les ouvre : sinon elle s'arrête sans rien
   changer.
2. Sauvegarde l'ancien `.env` dans `.env.avant-rotation-<date>` (droits 600, ignoré par git) et
   écrit les nouvelles valeurs dans `.env.rotation-en-cours`.
3. Change la clé des sauvegardes, Keycloak (administrateur et secret du client OpenID Connect),
   GlitchTip, le compte `administrator@lnm.fr`, puis les comptes de la base (root, application,
   API) en une seule instruction.
4. Écrit le `.env` et ses copies, vérifie que chaque nouveau secret ouvre son service, puis arrête
   les services.

**Si une étape rate**, ou sur Ctrl+C, tout revient à l'état d'avant. Après une coupure nette
(machine éteinte, `kill -9`), `doctor` le signale et le `rotate-secrets` suivant revient d'abord à
l'état d'avant ; il faut alors le relancer pour changer les secrets. Tant que
`.env.rotation-en-cours` existe, ne pas l'effacer.

**Après** :

- toutes les personnes connectées se reconnectent (nouvelle clé des jetons) ;
- le mot de passe de `administrator@lnm.fr` est le nouveau `LEARNAGEMENT_ADMINISTRATOR_PASSWORD`
  du `.env` ;
- un `READONLY_SERVICE_TOKEN` rempli est changé : le retransmettre aux projets qui l'utilisent ;
- la clé des certificats, les clés d'API, webhooks, mot de passe SMTP et accès à la destination des
  sauvegardes se changent à la main : la commande les liste avec l'endroit où le faire ;
- `.env.avant-rotation-<date>` contient les anciens secrets : le garder à l'abri, ou l'effacer une
  fois l'instance vérifiée.

**La clé des sauvegardes** : la nouvelle s'ajoute au dépôt, l'ancienne l'ouvre toujours, pour
restaurer avec les anciens accès. Après une fuite, la retirer dès qu'on n'en a plus besoin :

```bash
docker exec -it learnagement_data_mysql_backup_<instance> bash -c \
  'export RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-/backup}" RESTIC_PASSWORD="$BACKUP_PASSWORD";
   restic key list'
# puis, avec l'identifiant qui n'est pas marqué « * » :
#   restic key remove <identifiant>
```

Une clé retirée ne rechiffre pas le dépôt : qui a eu à la fois l'ancienne clé et l'accès au dépôt
a pu en lire les sauvegardes, et garder de quoi lire les suivantes. Dans ce cas, repartir d'un
dépôt neuf (nouveau `BACKUP_REPOSITORY` ou dossier vidé).

## Notes décimales (`V0.5.5`)

La migration `V0.5.5` passe les notes en `DECIMAL(4,2)`, de 0 à 20, et n'en garde qu'une par
étudiant, module, type et date. Elle n'efface ni ne modifie aucune note : s'il y en a hors de 0 à
20 ou en double, elle s'arrête avant tout changement et donne leur nombre.

**Avant la mise à jour**, les repérer (lecture seule, aucune ligne : rien à faire) :

```sql
SELECT id_etudiant, id_module, id_evaluation_type, date,
       GROUP_CONCAT(id_classical_evaluation) AS lignes, GROUP_CONCAT(evaluation) AS notes
FROM ETU_classical_evaluation
GROUP BY id_etudiant, id_module, id_evaluation_type, date
HAVING COUNT(*) > 1;

SELECT id_classical_evaluation, id_etudiant, id_module, evaluation
FROM ETU_classical_evaluation
WHERE evaluation < 0 OR evaluation > 20;
```

La note à garder se décide avec le responsable du module, jamais par un script. **Si la migration
s'est arrêtée** : corriger les notes, effacer l'échec de l'historique de Flyway, puis relancer
l'instance.

```bash
podman compose -f deploy/compose.yaml run --rm --no-deps flyway_<instance> repair
```

## Séances prévues (`V0.5.6`)

La migration `V0.5.6` refait `EXT_seance_planned`, qu'aucun code n'écrivait. S'il y a des lignes,
ajoutées à la main, elle s'arrête avant tout changement. Les sauvegarder, vider la table, effacer
l'échec de l'historique de Flyway (`flyway_<instance> repair`, comme ci-dessus), puis relancer
l'instance.

## Stages et carte (`V0.5.8`)

La migration `V0.5.8` rend un stage unique par étudiant et date de début. Elle n'efface ni ne
modifie aucun stage : si un étudiant en a deux qui commencent le même jour, elle s'arrête avant
tout changement et donne le nombre de couples en cause.

**Avant la mise à jour**, les repérer (lecture seule, aucune ligne : rien à faire) :

```sql
SELECT id_etudiant, date_debut, GROUP_CONCAT(id_stage) AS stages
FROM LNM_stage
GROUP BY id_etudiant, date_debut
HAVING COUNT(*) > 1;
```

Le stage à garder, ou la date à corriger, se décide avec le responsable des stages, jamais par un
script. Si la migration s'est arrêtée : corriger, puis `repair` comme pour les notes ci-dessus.

**La carte** situe une ville d'après la table `LNM_city`, vide en production : tant qu'une ville n'y
est pas, ses stages sont comptés « sans coordonnées ». Pour l'ajouter, avec les coordonnées du
centre de la ville (jamais d'une adresse) et le pays tel que les stages l'écrivent :

```sql
INSERT INTO LNM_city (name, country, latitude, longitude)
VALUES ('Annecy', 'France', 45.8992, 6.1294);
```
