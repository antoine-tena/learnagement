# Carnet d'exploitation

Pour faire tourner Learnagement en production sans connaître son histoire. Chaque partie se suit
seule, dans l'ordre. Le détail de chaque réglage est dans [prod.md](prod.md).

- Toutes les commandes se lancent sur le serveur, dans le dossier du dépôt, avec le compte qui a
  installé l'instance. Avec docker au lieu de podman, remplacer `podman` par `docker`.
- L'instance de production s'appelle `prod` : ses conteneurs finissent par `_prod`.
- **Jamais** `start --from-scratch`, `podman system prune --volumes` ni `podman volume prune` : ils
  effacent la base.
- Aucun mot de passe ici ni dans un ticket. Ils sont dans le `.env` du serveur.

| Ce qui arrive | Aller à |
|---|---|
| Rien n'est installé | [Installer](#installer) |
| Une nouvelle version est prête | [Mettre à jour](#mettre-à-jour) |
| Le site ne répond plus | [Le site ne répond plus](#le-site-ne-répond-plus) |
| Le disque ou la base est plein | [Le disque est plein](#le-disque-est-plein) |
| Des données ont été perdues ou abîmées | [Restaurer](#restaurer) |
| Un mot de passe ou des données ont fuité | [Une fuite](#une-fuite) |
| Le navigateur signale un certificat expiré | [Un certificat expiré](#un-certificat-expiré) |
| Quelqu'un demande ses données ou leur effacement | [conservation.md](legal/conservation.md) |

## Ce qu'il faut avoir reçu

À vérifier un jour calme, pas le jour de la panne. Noter où se trouve chaque accès dans le coffre de
l'université, jamais dans ce dépôt.

- [ ] Un compte sur le serveur, avec `sudo`, et l'adresse du serveur.
- [ ] Le droit de lire le dépôt, et le nom de la branche en production (`main`).
- [ ] Une copie du `.env` de production **hors du serveur**. Sans `BACKUP_PASSWORD`, aucune
      sauvegarde ne se relit.
- [ ] L'accès à la destination des sauvegardes (`BACKUP_REPOSITORY`).
- [ ] Qui gère le nom de domaine, le pare-feu et le CAS à l'université.
- [ ] Qui prévenir en cas de fuite : le délégué à la protection des données et le responsable de la
      sécurité informatique.
- [ ] Où arrivent les alertes (`BACKUP_ALERT_URL`, GlitchTip) et qui les lit.

## Installer

Il faut Linux, git, [uv](https://docs.astral.sh/uv/getting-started/installation/), podman avec
podman-compose (ou docker), et les ports 80 et 443 ouverts.

1. Récupérer le code, puis demander au lanceur ce qui manque sur la machine :

   ```bash
   git clone --branch main <adresse du dépôt> learnagement && cd learnagement
   uv run python Learnagement.py doctor
   ```

   Il propose une commande par problème. Avec podman sans root, ouvrir aussi les ports 80 et 443 pour
   de bon, démarrer son socket, et laisser tourner les services après la déconnexion :

   ```bash
   echo 'net.ipv4.ip_unprivileged_port_start=80' | sudo tee /etc/sysctl.d/90-learnagement.conf
   sudo sysctl --system
   systemctl --user enable --now podman.socket
   sudo loginctl enable-linger "$USER"
   ```

2. Créer le `.env`. Les questions portent sur trois mots de passe à inventer (base root, base,
   administrateur), puis le mode : `domain` avec un vrai nom de domaine, `local` sinon.

   ```bash
   uv run python Learnagement.py generate-env --env prod
   ```

3. Compléter le `.env` à la main ; chaque ligne est expliquée dans `deploy/env.skeleton`.

   | Variables | Quoi mettre |
   |---|---|
   | `CAS_HOST`, `CAS_ALLOWED_GROUPS_4_*` | la connexion de l'université ; à demander à son service informatique |
   | `BACKUP_REPOSITORY`, `BACKUP_ALERT_URL` | où vont les sauvegardes et leurs alertes ([prod.md](prod.md#brancher-une-destination)) |
   | `ADE_ICAL_SYNC` | `false` tant que `ADE_ICAL_LINKS_FILE` ne désigne pas le vrai fichier des liens : sinon le démarrage échoue au bout de cinq minutes |
   | `LEGAL_*` | ce qu'affichent les pages légales ([legal](legal/README.md)) |
   | `ACME_STAGING` | mode `domain` : `true` pour un premier essai, puis `false` |

4. Créer les certificats internes, puis démarrer. Le lanceur demande des données de départ : appuyer
   sur Entrée pour une base vide.

   ```bash
   uv run python -m launcher.security
   uv run python Learnagement.py start
   ```

   Le premier démarrage construit les images : compter plusieurs minutes. Les adresses du site
   s'affichent quand tout est prêt. **Fermer le terminal arrête le site** : l'étape 5 règle cela.

5. Vérifier ([la liste](#vérifier-que-tout-va)), puis arrêter avec Ctrl+C et confier l'instance à
   systemd, qui la relance avec le serveur. Écrire `~/.config/systemd/user/learnagement.service`, avec
   le vrai chemin du dépôt et celui que donne `which uv` :

   ```ini
   [Unit]
   Description=Learnagement
   After=network-online.target podman.socket

   [Service]
   WorkingDirectory=/chemin/vers/learnagement
   ExecStart=/chemin/vers/uv run python Learnagement.py start
   ExecStop=/chemin/vers/uv run python Learnagement.py stop
   TimeoutStopSec=300
   # Un arrêt demandé sort avec ce code : ce n'est pas une panne
   SuccessExitStatus=130

   [Install]
   WantedBy=default.target
   ```

   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now learnagement
   journalctl --user -u learnagement -f        # suivre le démarrage ; Ctrl+C n'arrête que l'affichage
   ```

   Ensuite, arrêter et relancer se font par `systemctl --user stop learnagement` et
   `systemctl --user start learnagement`.

6. Copier le `.env` hors du serveur, dans le coffre de l'université.

## Vérifier que tout va

- [ ] `uv run python Learnagement.py doctor` ne signale rien de bloquant.
- [ ] L'accueil s'ouvre, et une vraie personne se connecte par le CAS.
- [ ] Les tableaux de bord s'ouvrent depuis le menu.
- [ ] La dernière sauvegarde a moins d'un jour :

  ```bash
  podman exec learnagement_data_mysql_backup_prod /bin/bash /opt/backup.sh health && echo "sauvegarde saine"
  ```

- [ ] Les pages légales n'affichent plus « À compléter par l'établissement ».

## Mettre à jour

1. Lire « Changements d'interface » dans le [README](../README.md) et les parties de
   [prod.md](prod.md) qui nomment une migration. Annoncer la coupure.
2. Sauvegarder, noter l'identifiant de l'instantané et la version du code :

   ```bash
   podman exec learnagement_data_mysql_backup_prod /bin/bash /opt/backup.sh once
   podman exec learnagement_data_mysql_backup_prod bash -c \
     'export RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-/backup}" RESTIC_PASSWORD="$BACKUP_PASSWORD"; restic snapshots'
   git rev-parse HEAD
   ```

3. Arrêter, prendre la nouvelle version, relancer. Les migrations de la base passent au démarrage.

   ```bash
   systemctl --user stop learnagement
   git pull --ff-only
   systemctl --user start learnagement
   ```

4. [Vérifier](#vérifier-que-tout-va).

**Revenir en arrière.** Les migrations ne se défont pas : il faut l'ancien code **et** la sauvegarde
de l'étape 2. Ce qui a été saisi depuis est perdu.

```bash
systemctl --user stop learnagement
git checkout <version notée>
podman compose -f deploy/compose.yaml up -d data_mysql_prod data_mysql_backup_prod
uv run python Learnagement.py restore-backup <identifiant>
systemctl --user start learnagement
```

Avant la mise à jour suivante, revenir sur la branche : `git switch main`.

## Restaurer

1. Couper les accès à la base en gardant la base et la sauvegarde. Si le site ne tourne plus,
   démarrer seulement ces deux-là :

   ```bash
   systemctl --user stop learnagement
   podman compose -f deploy/compose.yaml up -d data_mysql_prod data_mysql_backup_prod
   ```

2. Choisir l'instantané (la commande `restic snapshots` de la [mise à jour](#mettre-à-jour)). Si la
   base répond encore, en garder l'état actuel, même abîmé :

   ```bash
   podman exec learnagement_data_mysql_backup_prod /bin/bash /opt/backup.sh once
   ```

3. Restaurer, puis relancer. **La base actuelle est remplacée.** Après l'étape 2, `latest` désigne
   l'état abîmé : donner l'identifiant.

   ```bash
   uv run python Learnagement.py restore-backup <identifiant>
   systemctl --user start learnagement
   ```

4. [Vérifier](#vérifier-que-tout-va), puis dire aux utilisateurs depuis quand leurs saisies sont
   perdues.
5. Refaire les effacements demandés depuis la date de l'instantané : la restauration ramène les
   données des personnes concernées (`purge-personal-data --student-id`,
   [conservation.md](legal/conservation.md)).

Sur un serveur neuf : suivre [Installer](#installer) jusqu'à l'étape 4, en remettant l'ancien `.env`
au lieu de l'étape 2, puis reprendre ici. Avec des sauvegardes locales, recopier aussi
`database/backup/`.

## Le site ne répond plus

1. Demander au lanceur ; il montre les conteneurs en échec, leurs dernières lignes de journal et la
   commande qui règle chaque problème :

   ```bash
   uv run python Learnagement.py doctor
   systemctl --user status learnagement
   journalctl --user -u learnagement --since "1 hour ago"
   ```

2. Le disque : `df -h`. Plein à plus de 95 % : [Le disque est plein](#le-disque-est-plein).
3. Garder les journaux avant de relancer, car l'arrêt les efface avec les conteneurs :

   ```bash
   mkdir -p ~/incident && podman ps -a > ~/incident/conteneurs.txt
   for name in backend_python php python_web_server data_mysql reverse_proxy_traefik; do
     podman logs "learnagement_${name}_prod" > ~/incident/"$name".log 2>&1
   done
   chmod -R go-rwx ~/incident
   ```

4. Relancer : `systemctl --user stop learnagement`, puis `systemctl --user start learnagement`.
5. Lire le message de `journalctl` si le démarrage s'arrête :

   | Le message parle de | Cause probable | Que faire |
   |---|---|---|
   | « Tous les conteneurs ne sont pas prêts » | un conteneur est malade : `doctor` dit lequel | s'il s'agit de `data_mysql_backup`, régler la destination des sauvegardes, ou `BACKUP=false` le temps de relancer ; de `ade_ical_sync`, `ADE_ICAL_SYNC=false` |
   | « socket de podman est absent » | podman a redémarré sans son socket | `systemctl --user enable --now podman.socket` |
   | un programme introuvable dans un conteneur, une erreur de podman | un raté passager du serveur | relancer une fois ; si cela revient, garder les journaux et regarder le disque |
   | Flyway, « Migrate failed » | une migration refuse les données | ne rien effacer ; lire la partie de [prod.md](prod.md) qui nomme la migration, ou revenir en arrière |

   Remettre `BACKUP=true` dès que la destination répond : sans elle, ni sauvegarde ni effacement
   automatique des données.

| Conteneur | Sans lui |
|---|---|
| `learnagement_reverse_proxy_traefik_prod` | rien ne répond |
| `learnagement_php_prod` | le site |
| `learnagement_backend_python_prod` | la connexion et toutes les données |
| `learnagement_data_mysql_prod` | idem : c'est la base |
| `learnagement_python_web_server_prod` | les tableaux de bord |
| `learnagement_keycloak_prod` | la connexion par OpenID Connect |

## Le disque est plein

1. Trouver ce qui prend la place :

   ```bash
   df -h
   podman system df
   du -sh database/backup deploy/log
   podman exec learnagement_data_mysql_prod du -sh /var/lib/mysql
   ```

2. Libérer, du moins risqué au plus risqué, en refaisant `df -h` après chaque ligne :

   ```bash
   podman image prune                          # les anciennes images des mises à jour
   truncate -s 0 deploy/log/php/*.log          # les journaux d'Apache ; les copier avant s'ils servent
   podman exec learnagement_data_mysql_prod sh -c \
     'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -e "PURGE BINARY LOGS BEFORE NOW() - INTERVAL 2 DAY"'
   ```

   La dernière efface les journaux internes de MySQL de plus de deux jours, pas les données.

3. Ne jamais effacer un fichier de `database/backup/` à la main : c'est un seul dépôt, qui deviendrait
   illisible. Mettre plutôt les sauvegardes ailleurs
   ([prod.md](prod.md#brancher-une-destination)).
4. Relancer, puis lancer une sauvegarde (`backup.sh once`) : celle de la nuit a pu échouer.

## Une fuite

Un mot de passe publié, un `.env` lisible, des données vues par quelqu'un qui n'aurait pas dû.

1. Noter l'heure, puis **garder les journaux** (étape 3 du [site qui ne répond
   plus](#le-site-ne-répond-plus)) et copier `deploy/log/php/`.
2. Couper le site si la fuite continue : `systemctl --user stop learnagement`.
3. Prévenir **le jour même** le délégué à la protection des données et le responsable de la sécurité
   de l'université. Si des données personnelles sont touchées, l'université a 72 heures pour
   [prévenir la CNIL](https://www.cnil.fr/fr/notifier-une-violation-de-donnees-personnelles). La
   décision est la sienne : lui donner les faits, les personnes et les données concernées.
4. Fermer la cause : retirer le fichier publié, corriger, désactiver le compte en cause.
5. Changer tous les secrets, instance arrêtée. La commande n'a pas encore servi sur une vraie
   instance : lire d'abord [prod.md](prod.md#changer-tous-les-secrets), qui dit aussi ce qui se
   change à la main.

   ```bash
   uv run python Learnagement.py rotate-secrets
   systemctl --user start learnagement
   ```

   Un secret passé par git reste dans l'historique : le changer, pas seulement l'effacer.
6. [Vérifier](#vérifier-que-tout-va), recopier le nouveau `.env` dans le coffre, écrire ce qui s'est
   passé et ce qui l'empêchera.

## Un certificat expiré

```bash
openssl x509 -enddate -noout -in deploy/certs/internal/cert.pem      # entre le site et l'API
openssl x509 -enddate -noout -in deploy/certs/traefik/local.pem      # mode local : navigateur
```

- **Le site s'ouvre mais plus personne ne se connecte** : le certificat interne dure un an et **ne se
  renouvelle pas seul**. Le refaire, puis relancer ; le mettre à l'agenda chaque année.

  ```bash
  uv run python -m launcher.security
  systemctl --user stop learnagement
  systemctl --user start learnagement
  ```

- **Le navigateur refuse le site, mode `local`** : le certificat est refait au démarrage quand il lui
  reste moins de 30 jours. Relancer suffit. Un nouveau poste doit installer
  `deploy/certs/traefik/ca.pem`.
- **Le navigateur refuse le site, mode `domain`** : Traefik renouvelle seul auprès de Let's Encrypt.
  Vérifier dans le `.env` que `ACME_STAGING=false`, que le port 80 est ouvert depuis Internet, que le
  nom de domaine mène au serveur, puis lire
  `podman logs learnagement_reverse_proxy_traefik_prod`.

## Répéter sans Flavien

Le carnet n'est bon que si quelqu'un d'autre s'en est servi. Une fois par an, et à chaque nouvel
exploitant : une personne qui n'a jamais installé Learnagement prend une machine **vide**, sans aucune
donnée réelle, et suit seule « Installer », « Mettre à jour » (depuis la version précédente) et
« Restaurer ». Mode `local`, `CAS_HOST` vide. Celui qui sait regarde et se tait ; chaque question
posée est une ligne à réécrire ici.

| Date | Qui (rôle, pas de nom) | Installer | Mettre à jour | Restaurer | Ce qui a bloqué |
|---|---|---|---|---|---|
| à faire | | | | | |
