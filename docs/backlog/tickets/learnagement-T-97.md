# learnagement#T-97 · Sauvegarde incrémentale de la base dans un conteneur à côté
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-12
- **Effort**: M · **Owner**: — · **Due**: — · **Session**: claude sonnet high, feat/t97-backup-sidecar
- **Touches**: `deploy/backup/`, `deploy/compose/` (fragment de sauvegarde), `launcher/db.py`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: synchro learnagement#T-93 ; `upstream/dev` ajoute `db_backup.py` (`5f6c9da4`) : sauvegarde des données seules, étiquetée par la version du schéma

Le fork a déjà un conteneur `data_mysql_backup` (`deploy/backup/backup.sh`) : un `mysqldump`
complet par jour, envoyé dans restic, qui déduplique. Ce qui manque : une perte de données
bornée à moins d'une journée, et la version du schéma portée par chaque sauvegarde (l'idée de
Flavien), pour recharger une sauvegarde ancienne sur un code plus récent par Flyway.

- [ ] Choisir et écrire dans `docs/adr/` : journaux binaires de MySQL copiés en continu
      (puis WAL à la migration PostgreSQL), ou dumps restic plus fréquents ; critères : perte
      maximale, place disque, temps de restauration, passage à PostgreSQL
- [ ] Le conteneur de sauvegarde (sidecar) fait l'incrémental, garde un complet par jour,
      chaque instantané étiqueté par la version Flyway du schéma
- [ ] `backup.sh health` échoue si l'incrémental a plus de N minutes (variable nommée)
- [ ] Restauration à un instant donné documentée et essayée (`docs/prod.md`), sur une copie
- [ ] `db_backup.py` de Flavien : son principe (données seules + version) repris ici, pas
      son script à la racine
- [ ] Sauvegardes chiffrées, `umask 077` ([PERSONAL-DATA]) ; aucune donnée réelle dans les tests

## Tests attendus
| Cas | Attendu |
|---|---|
| Écriture en base, attente d'un intervalle | l'instantané suivant la contient |
| Restauration à T sur une base vide (données fictives) | état exact à T, rien après |
| Sauvegarde prise en `V0.4.6`, restaurée sur le code courant | Flyway migre jusqu'à la dernière version, données intactes |
| Incrémental arrêté depuis plus de N minutes | sonde rouge |
