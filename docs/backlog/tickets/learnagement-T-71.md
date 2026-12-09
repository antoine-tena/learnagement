# learnagement#T-71 · Un login et un mail uniques entre les trois tables de personnes
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `app/api/auth/`, `app/api/api/dependencies/user_loader.py`, `launcher/fake_data/`, `docs/glossary.md` ; migration oui ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 (point 15) ; learnagement#T-25

Flavien garde trois tables (étudiants, enseignants, administratifs) : une erreur ne doit pas
pouvoir faire d'un étudiant un administratif. Il compte régler les doublons par l'héritage, au
passage à PostgreSQL ; or une contrainte d'unicité ne s'applique pas entre tables héritées
(documentation de PostgreSQL, « Inheritance », section Caveats). Aujourd'hui, les triggers de
`V0.4.3__person_in_one_table.sql` (learnagement#T-25) refusent un login ou un mail déjà pris
ailleurs, mais ne passeront pas tels quels à PostgreSQL.

Décidé (plein pouvoir) : une **table commune des comptes**, qui ne porte que ce qui doit être
unique. Les trois tables restent, chacune avec son rôle.

- [ ] Reproduire d'abord : un test qui insère le même login dans deux tables et attend un refus
      venu d'une contrainte `UNIQUE`, pas d'un trigger (il échoue aujourd'hui)
- [ ] Mot du glossaire (`account` ?), ajouté à `docs/glossary.md` dans le même commit
- [ ] Migration de schéma, seule : table des comptes (`id`, `login` UNIQUE, `mail` UNIQUE en
      minuscules, `person_kind` `etudiant`/`enseignant`/`administratif`) ; chaque table de
      personnes gagne une clé étrangère UNIQUE vers elle
- [ ] Migration de données, à part : un compte par personne existante ; elle **s'arrête** et liste
      les doublons s'il en reste (`database/tools/people_in_several_tables.sql`), sans en choisir un
- [ ] Les triggers de `V0.4.3` retirés dans la même migration de schéma que la contrainte qui les
      remplace
- [ ] La connexion lit le compte, puis la table de son `person_kind` ; le rôle principal en vient
      toujours (`user_loader.py`)
- [ ] Données fictives et `test_account` créés par la nouvelle table
- [ ] Essai sur une MySQL 8.4 jetable avec le jeu fictif ; jamais sur la base de prod
- [ ] Si learnagement#T-74 (Alembic) est mergé avant : migrations Alembic, sinon `VX.Y.Z__*.sql`

## Tests attendus
| Cas | Attendu |
|---|---|
| Étudiant `jdupont`, puis enseignant `jdupont` | refus (contrainte `UNIQUE`), rien d'écrit |
| Mail `J.Dupont@univ-smb.fr` puis `j.dupont@univ-smb.fr` dans une autre table | refus |
| Base avec un doublon existant | migration arrêtée, le doublon listé, schéma inchangé |
| Connexion d'un enseignant après migration | même rôle et mêmes responsabilités qu'avant |
| Suppression d'un étudiant | son compte supprimé aussi, login à nouveau libre |

Après learnagement#T-74, avant learnagement#T-73 : trois migrations, une à la fois.
