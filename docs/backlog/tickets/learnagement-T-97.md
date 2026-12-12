# learnagement#T-97 · Sauvegarde en sidecar : destinations de Flavien et version du schéma
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in_progress
- **Opened**: 2026-12-12
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high, feat/t97-backup-sidecar
- **Touches**: `deploy/backup/`, `deploy/compose/` (fragment de sauvegarde), `deploy/env.*`, `launcher/backup_restore.py`, `launcher/cli_extra.py`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: mail de Flavien du 2026-12-09 (point 3.4) ; sa branche `feature/backup` (déjà dans le fork) et `db_backup.py` de `upstream/dev` (`5f6c9da4`)

Flavien veut un conteneur sidecar du serveur de base, une destination paramétrable (le plus
simple : un répertoire local, éventuellement un point de montage distant ; sinon un répertoire
distant par ftp, scp, sftp), une sauvegarde incrémentale ; un serveur de sauvegarde n'est pas une
priorité. Le fork a déjà le sidecar incrémental (learnagement#T-44 : `restic`, chiffré,
dédupliqué, sonde de santé). Restent ses destinations et son idée de `db_backup.py` : une
sauvegarde étiquetée par la version du schéma, rechargeable sur un code plus récent par Flyway.

- [x] Destinations par une seule variable (`BACKUP_REPOSITORY`) : répertoire local ou monté, `sftp:`
      (restic natif, remplace `scp`), `rclone:` ; FTP en clair (`ftp://`, `ftp:`, `rclone::ftp`)
      refusé dans `backup.sh` et écarté avec justification `[SECRETS]` dans `docs/prod.md`
      (essai live `sftp:` vers un conteneur de test à valider en phase Podman)
- [x] Chaque instantané étiqueté par la version Flyway du schéma (`flyway_schema_history`,
      `--tag schema:<version>` + `--tag learnagement`, fallback `schema:unknown`)
- [x] Restauration d'une sauvegarde ancienne : base vide, Flyway jusqu'à sa version, chargement,
      Flyway jusqu'à la dernière ; automatisée (`backup.sh schema-version`/`dump`,
      `launcher/backup_restore.py`, commande `restore-backup`) et documentée dans `docs/prod.md`
      (essai live MySQL/Flyway en conteneur à valider en phase Podman)
- [x] `db_backup.py` de `dev` : son principe repris ici, pas son script à la racine (learnagement#T-93)
- [ ] Proposé à Flavien (learnagement#T-89)

## Tests attendus
| Cas | Attendu |
|---|---|
| `BACKUP_REPOSITORY` = répertoire local, puis `sftp:` vers un conteneur de test | une sauvegarde et une restauration réussies dans les deux cas |
| Instantané pris | porte l'étiquette de la version Flyway courante |
| Sauvegarde prise en `V0.4.6`, restaurée sur le code courant | Flyway migre jusqu'à la dernière version, données intactes |
| Destination injoignable | sonde rouge, alerte envoyée, aucun mot de passe dans le journal |
