# learnagement#T-88 · Flyway applique les migrations
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-11
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `deploy/compose/`, `launcher/db.py`, `database/migrations/`, `docs/db/` ; migration oui (outil) ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-10 (`docs/adr/0001-flyway-pour-le-schema.md`) ; remplace learnagement#T-74

Aujourd'hui, les fichiers `VX.Y.Z__*.sql` ne sont appliqués qu'à la première initialisation de
MySQL (`launcher/db.py`, `docker-entrypoint-initdb.d`) : une base existante ne reçoit rien.

- [ ] Reproduire d'abord : sur une base existante du jeu fictif, ajouter une migration puis
      `start` ; elle n'est pas appliquée
- [ ] Un service Flyway (édition libre, image épinglée par digest) dans les fragments compose,
      lancé avant l'API ; `start` s'arrête s'il échoue
- [ ] Les triggers (`V0.99.0__trigger_init.sql`) deviennent `R__trigger_init.sql`, contenu
      inchangé : avec un numéro 0.99.0 déjà appliqué, Flyway ignorerait toute version suivante
- [ ] Base existante : `baseline` à la dernière version qu'elle contient, sans rien rejouer
- [ ] Les données initiales privées (`insertPrivateData.py`) chargées comme avant
- [ ] La sauvegarde et la restauration relisent `flyway_schema_history`
- [ ] README (« Changements d'interface ») et `docs/db/README.md`
- [ ] Essai sur une MySQL 8.4 jetable ; jamais sur la base de prod (premier passage en prod : un
      ticket `Post-release`)

## Tests attendus
| Cas | Attendu |
|---|---|
| Base neuve | mêmes tables, vues, triggers et procédures qu'avant ce ticket |
| Base existante, premier `start` | `baseline` posée, aucune donnée touchée |
| Nouvelle migration, `start` | appliquée une fois, inscrite dans `flyway_schema_history` |
| Deuxième `start` | rien d'appliqué |
| Deux fichiers de même version | `start` s'arrête et les nomme |
| Fichier déjà appliqué puis modifié | `start` s'arrête (somme de contrôle) |
