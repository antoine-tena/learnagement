# learnagement#T-211 · Deux étudiants homonymes peuvent être saisis
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `database/migrations-postgres/`, `app/api/domains/student_import/`, `app/api/auth/authenticate_cas/`, `launcher/fake_data/` ; migration oui ; contrat d'API non
- **Origin**: vu en faisant learnagement#T-210

`LNM_etudiant` impose un nom et un prénom uniques ensemble : le second « Martin, Léa » ne peut pas
entrer. Lu dans le schéma le 2026-12-22, pas encore reproduit sur une base :

- MySQL : `UNIQUE KEY SECONDARY (nom, prenom)` (`V0.0.0__schema_init.sql`), jamais retirée depuis ;
- PostgreSQL : `CONSTRAINT secondary_lnm_etudiant UNIQUE (nom, prenom)`
  (`V0.4.6__schema_init_postgres.sql`).

Le mail et le login sont déjà uniques : ce sont eux qui distinguent deux personnes.

## Ce qui s'appuie dessus

- **Le lien CAS** (`authenticate_cas/provisioning.py`) : toute `IntegrityError` y est prise pour
  « déjà enregistré ». Un homonyme n'est donc pas créé, le journal dit
  `auth.cas_already_provisioned`, et sa connexion échoue sans explication.
- **L'import des étudiants** (`student_import/analysis.py`) ne contrôle que le mail : l'homonyme
  passe l'aperçu, puis son insertion échoue.
- **Les vues `ExplicitSecondaryKs_LNM_etudiant`**, bâties sur la clé `SECONDARY` (learnagement#T-118),
  donnent le nom affiché dans les stages, les absences et les listes, et `user_loader.py` en fait un
  nom de rôle : deux homonymes auraient le même. Vérifier qu'aucun droit n'en dépend.

## À faire

- [ ] Reproduire : insérer deux homonymes de mails différents, sur MySQL et PostgreSQL
- [ ] Remplacer la contrainte par un index simple, et garder les vues lisibles sans elle
- [ ] Dans le lien CAS, ne dire « déjà enregistré » que si le login ou le mail existe
- [ ] Relever les écrans où deux homonymes ne se distinguent pas, et y ajouter la promo ou le numéro
- [ ] Un couple d'homonymes dans le jeu fictif

## Tests attendus
| Cas | Attendu |
|---|---|
| Deux « Martin, Léa », mails différents | deux lignes, deux numéros, sur les deux moteurs |
| Même mail deux fois | refusé, comme aujourd'hui |
| Première connexion CAS d'un homonyme | compte créé, connexion réussie |
| Import d'un fichier qui contient un homonyme | étudiant créé |
| Un homonyme ouvre la fiche, les notes ou les absences de l'autre | `403` |
| Migration sur une base peuplée | mêmes lignes avant et après |

## Done when

Deux étudiants de même nom ont chacun leur compte, leurs notes et leurs droits, sur MySQL et sur
PostgreSQL.
