# learnagement#T-71 · Une table mère des comptes au-dessus des trois tables
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: blocked — waiting for learnagement#T-39 et la réponse de Flavien (colonne `type`)
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `app/api/auth/`, `app/api/api/dependencies/user_loader.py`, `launcher/fake_data/`, `docs/glossary.md` ; migration oui ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-10 (`docs/adr/0002-table-mere-des-personnes.md`) ; learnagement#T-25

La branche `feat/t71-unique-account-table` (2026-12-10) suit l'ancienne forme, avant PostgreSQL et
sans clé primaire partagée : **ne pas la merger**.

En attendant, les triggers de `V0.4.3__person_in_one_table.sql` protègent le fork ; sur le `dev`
de Flavien, rien ne le fait et la connexion cherche d'abord parmi les administratifs.

- [ ] Reproduire d'abord : le même login dans deux tables, refus attendu d'une contrainte
- [ ] Migration de schéma, seule : table `account` (`id`, `login` UNIQUE, `mail` UNIQUE en
      minuscules, `type` `etudiant`/`enseignant`/`administratif`, UNIQUE (`id`, `type`)) ; chaque
      table fille a pour clé primaire `id`, une colonne `type` fixée par `CHECK` et la clé
      étrangère (`id`, `type`)
- [ ] Migration de données, à part : un compte par personne, numéros réattribués, toutes les
      références suivies ; elle s'arrête et liste les doublons sans en choisir un
- [ ] Les triggers de `V0.4.3` retirés avec la contrainte qui les remplace
- [ ] La connexion lit le compte puis la table de son `type` (`user_loader.py`)
- [ ] Les écrans générés par MRDBF retrouvent login et mail dans `account`
- [ ] Données fictives et `test_account` ; mot ajouté à `docs/glossary.md`
- [ ] Essai sur une PostgreSQL jetable avec le jeu fictif ; jamais sur la base de prod

## Tests attendus
| Cas | Attendu |
|---|---|
| Compte 42 `enseignant`, puis ligne 42 dans `administratif` | refus (clé étrangère) |
| Ligne `administratif` avec `type` = `enseignant` | refus (`CHECK`) |
| `type` d'un compte changé alors que sa ligne fille existe | refus |
| Même login ou même mail (casse différente) deux fois | refus (`UNIQUE`) |
| Base avec un doublon existant | migration arrêtée, doublon listé, schéma inchangé |
| Connexion d'un enseignant après migration | même rôle et mêmes responsabilités |
| Références (absences, stages, rôles) après renumérotation | même personne qu'avant |
