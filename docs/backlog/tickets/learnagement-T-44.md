# learnagement#T-44 · Des sauvegardes incrémentales, chiffrées, vers une destination au choix
- **Type**: bug
- **Priority**: 🔴 critical
- **Status**: todo
- **Opened**: 2026-11-17
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `deploy/backup/`, `deploy/compose/` (sauvegarde), `deploy/env.*`, `launcher/env.py`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: lecture du code, 2026-11-17 ; réponse de Flavien du 2026-12-09 (point 3.4) et sa branche `origin/feature/backup` (3aedf307)

La base de production (stages, bientôt mobilité, environ 400 étudiants) est sauvegardée chaque
jour par le conteneur `data_mysql_backup`, à côté de MySQL (`deploy/backup/backup.sh`) : c'est
déjà le conteneur « sidecar » que Flavien propose. Chaque sauvegarde est aujourd'hui un dump
complet, et la copie hors du serveur n'accepte qu'un dossier monté. Flavien veut une destination
paramétrable (dossier local, éventuellement montage distant, ftp, scp, sftp…) et tient plus à
l'**incrémental** qu'à un serveur de sauvegarde dédié.

Décidé (plein pouvoir, Flavien n'a pas choisi d'outil) : **restic** dans le sidecar.
`mysqldump --single-transaction | restic backup --stdin` : restic découpe et déduplique, chaque
sauvegarde n'envoie que ce qui a changé, tout est chiffré avant de partir, et une seule variable
dit où : un dossier (local ou monté), `sftp:`, `rest:`, `s3:`, ou `rclone:` pour le reste (ftp
compris). Les binlogs MySQL (restauration à la minute) sont écartés pour l'instant : plus lourds
à restaurer, sans besoin exprimé.

- [ ] Reproduire d'abord : un test qui échoue tant que deux sauvegardes de la même base
      envoient deux fois son volume
- [ ] Image du sidecar avec `mysqldump` et `restic` épinglés (digest) ; `backup.sh` passe à restic,
      même planification (`BACKUP_AT`), même sonde `health`, même `BACKUP_ALERT_URL`
- [ ] Variables : `BACKUP_REPOSITORY` (défaut : le dossier `BACKUP_DIRECTORY`), `BACKUP_PASSWORD`
      généré par le lanceur comme les autres secrets, identifiants de la destination passés
      par le `.env` seulement ; jamais dans un log
- [ ] Rétention par `restic forget --prune` : 7 quotidiennes, 4 hebdomadaires, 12 mensuelles, et
      rien au-delà de la durée de conservation des données (learnagement#T-73)
- [ ] `restic check` une fois par semaine ; un échec compte comme une sauvegarde ratée
- [ ] Les anciennes variables (`BACKUP_OFFSITE`, `BACKUP_OFFSITE_DIRECTORY`,
      `BACKUP_RETENTION_DAYS`) : lues une version encore avec un avertissement, puis retirées ;
      README, « Changements d'interface »
- [ ] Reprendre de `feature/backup` (`bd_backup.py`, Flavien) ce que restic ne couvre pas : son
      montage `cifs`/`nfs`/`sshfs` reste possible côté hôte, documenté, pas dans le sidecar.
      Commit : `Repris de 3aedf307 (Flavien Vernier).`
- [ ] Essai sur une MySQL 8.4 jetable avec le jeu fictif : deux sauvegardes, la seconde petite ;
      restauration complète dans une base vide, mêmes comptes de lignes ; destination dossier et
      `sftp:` (conteneur sftp jetable)
- [ ] `docs/prod.md` : brancher une destination, restaurer, changer le mot de passe du dépôt

## Tests attendus
| Cas | Attendu |
|---|---|
| Deuxième sauvegarde d'une base inchangée | ajoute moins de 5 % de la première |
| Destination injoignable | sonde `unhealthy`, `BACKUP_ALERT_URL` appelée, état `last_error` |
| `BACKUP_PASSWORD` faux | échec, rien d'écrit en clair |
| Restauration de la dernière sauvegarde | mêmes comptes de lignes par table que la base d'origine |

L'alerte elle-même arrive par le suivi de production, learnagement#T-70.
